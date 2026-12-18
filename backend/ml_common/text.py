"""Dependency-light text normalisation and concept matching (shared by training and inference)."""
import re
from functools import lru_cache

STOPWORDS = frozenset(
    "a an the is are was were be been being am of to in on at for with by from as and or but if then so that "
    "this these those it its i you he she we they me my your our their do does did done have has had can could "
    "would should will may might just also very really about into than which who whom what when where how why "
    "there here such other some any each more most up out over".split()
)
FILLER_WORDS = ("um", "uh", "like", "you know", "basically", "actually", "kind of", "sort of", "i mean", "literally")
_TOKEN_RE = re.compile(r"[a-z0-9]+(?:\+\+|#)?")


def tokenize(text: str) -> list[str]:
    return _TOKEN_RE.findall((text or "").lower())


def stem(w: str) -> str:
    """Tiny deterministic suffix stripper (applied identically to answers and concepts)."""
    if len(w) <= 2:
        return w
    if w.endswith("ies") and len(w) > 4:
        w = w[:-3] + "y"
    elif w.endswith("sses"):
        w = w[:-2]
    elif w.endswith(("ches", "shes", "xes", "zes")):
        w = w[:-2]
    elif w.endswith("s") and not w.endswith(("ss", "us", "is")):
        w = w[:-1]
    if w.endswith("ing") and len(w) > 4:
        w = w[:-3]
    elif w.endswith("ed") and len(w) > 3:
        w = w[:-2]
    if w.endswith("e") and len(w) > 2:
        w = w[:-1]
    return w


def normalize_tokens(text: str, drop_stop: bool = True) -> list[str]:
    return [stem(t) for t in tokenize(text) if not (drop_stop and t in STOPWORDS)]


def tokenize_norm(text: str) -> list[str]:
    """Tokenizer handed to TfidfVectorizer (module-level so it pickles)."""
    return normalize_tokens(text)


def normalize_text(text: str) -> str:
    return " ".join(normalize_tokens(text))


@lru_cache(maxsize=None)
def phrase_tokens(phrase: str) -> tuple:
    toks = tokenize(phrase)
    content = tuple(stem(t) for t in toks if t not in STOPWORDS)
    return content or tuple(stem(t) for t in toks)


def parse_spec(spec: str) -> list[tuple[str, list[str]]]:
    """'concept|alt1|alt2;;concept2' -> [(concept, [phrases...]), ...]"""
    items = []
    for chunk in (spec or "").split(";;"):
        parts = [p.strip() for p in chunk.split("|") if p.strip()]
        if parts:
            items.append((parts[0], parts))
    return items


def concept_scores(answer: str, spec: str, extra_stems=None) -> list[tuple[str, float]]:
    """Fraction of a concept's (or any alternative phrase's) tokens present in the answer."""
    ans = {stem(t) for t in tokenize(answer)}
    if extra_stems:
        ans |= set(extra_stems)
    out = []
    for concept, phrases in parse_spec(spec):
        best = 0.0
        for ph in phrases:
            toks = phrase_tokens(ph)
            if toks:
                best = max(best, sum(t in ans for t in toks) / len(toks))
        out.append((concept, best))
    return out


def coverage(scores, threshold: float = 0.66) -> float:
    return sum(s >= threshold for _, s in scores) / len(scores) if scores else 0.0
