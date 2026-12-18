"""spaCy/NLTK preprocessing + entity/skill extraction shared by resume parsing and answer analysis."""
import logging
import re
import threading

import spacy
from spacy.matcher import PhraseMatcher

from ..config import SPACY_MODEL
from ml_common.text import STOPWORDS, normalize_tokens, stem
from .skills import FOCUS_TERMS, SKILLS

log = logging.getLogger("nlp")
_lock = threading.Lock()
_inst = None


class NLPPipeline:
    def __init__(self):
        try:
            self.nlp = spacy.load(SPACY_MODEL)
            self.model_name = SPACY_MODEL
        except OSError:
            log.warning("spaCy model '%s' missing - using blank English + rule-based fallback. Run: python -m spacy download %s", SPACY_MODEL, SPACY_MODEL)
            self.nlp = spacy.blank("en")
            self.nlp.add_pipe("sentencizer")
            self.model_name = "blank-fallback"
        self.has_ner = self.nlp.has_pipe("ner")
        self.matcher = PhraseMatcher(self.nlp.vocab, attr="LOWER")
        self.canon, self.category = {}, {}
        for name, (cat, aliases) in SKILLS.items():
            terms = {name, *aliases}
            self.matcher.add(name, [self.nlp.make_doc(t) for t in terms])
            self.canon[name], self.category[name] = name, cat
        self.focus_matcher = PhraseMatcher(self.nlp.vocab, attr="LOWER")
        self.focus_matcher.add("FOCUS", [self.nlp.make_doc(t) for t in FOCUS_TERMS])
        try:  # NLTK stopwords augment the built-in list when the corpus is available
            from nltk.corpus import stopwords
            self.stop = set(stopwords.words("english")) | set(STOPWORDS)
        except Exception:
            self.stop = set(STOPWORDS)

    def find_skills(self, doc) -> list[str]:
        found = []
        for mid, s, e in sorted(self.matcher(doc), key=lambda m: (m[1], -(m[2] - m[1]))):
            name = self.nlp.vocab.strings[mid]
            if name not in found:
                found.append(name)
        # "Spring" inside "Spring Boot", "Java" inside "JavaScript" are different tokens so no substring noise
        return found

    def analyze(self, text: str) -> dict:
        doc = self.nlp(text or "")
        sents = [s.text.strip() for s in doc.sents if s.text.strip()]
        toks = [t for t in doc if not t.is_space]
        content = [t for t in toks if t.is_alpha and t.lower_ not in self.stop]
        lemmas = [(t.lemma_.lower() if doc.has_annotation("LEMMA") and t.lemma_ else stem(t.lower_)) for t in content]
        pos = {}
        for t in toks:
            if t.pos_:
                pos[t.pos_] = pos.get(t.pos_, 0) + 1
        focus = []
        for _, s, e in self.focus_matcher(doc):
            f = doc[s:e].text.lower()
            if f not in focus:
                focus.append(f)
        chunks = [c.text for c in doc.noun_chunks][:10] if doc.has_annotation("DEP") else []
        return {
            "sentences": sents, "token_count": len(toks), "tokens": [t.text for t in toks][:80], "lemmas": lemmas, "pos_counts": pos,
            "pos_tags": [(t.text, t.pos_) for t in toks[:25]] if pos else [], "entities": [(e.text, e.label_) for e in doc.ents],
            "skills": self.find_skills(doc), "focus_terms": focus, "noun_chunks": chunks, "stopword_free_tokens": [t.text for t in content],
        }


def get_nlp() -> NLPPipeline:
    global _inst
    with _lock:
        if _inst is None:
            _inst = NLPPipeline()
    return _inst


def clean_text(text: str) -> str:
    text = text.replace("\u00a0", " ").replace("\uf0b7", "•").replace("\u2022", "•")
    text = re.sub(r"-\n(?=[a-z])", "", text)                  # de-hyphenate line breaks
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return "\n".join(l.rstrip() for l in text.splitlines()).strip()
