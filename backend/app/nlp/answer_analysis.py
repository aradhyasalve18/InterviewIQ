"""Rule-based communication indicators + score assembly (kept separate from the ML classifier)."""
import re

from ..config import SCORE_WEIGHTS, ScoreWeights
from ml_common.text import FILLER_WORDS, normalize_tokens, tokenize


def _syllables(w: str) -> int:
    return max(1, len(re.findall(r"[aeiouy]+", w.lower())))


def communication_indicators(text: str, sentences: list[str], expected_words: int) -> dict:
    words = tokenize(text)
    n = len(words)
    n_sent = max(1, len(sentences))
    low = " " + " ".join(words) + " "
    fillers = {f: len(re.findall(r"\b" + re.escape(f) + r"\b", low)) for f in FILLER_WORDS}
    fillers = {k: v for k, v in fillers.items() if v}
    filler_count = sum(fillers.values())
    content = normalize_tokens(text)
    rep = 1 - len(set(content)) / len(content) if len(content) >= 8 else 0.0
    flesch = 206.835 - 1.015 * (n / n_sent) - 84.6 * (sum(_syllables(w) for w in words) / max(1, n)) if n else 0.0
    target = min(60, max(15, expected_words // 2))
    length_adequacy = min(1.0, n / target)
    if n > 250:
        length_adequacy *= 0.8
    filler_score = max(0.0, 1 - 5 * (filler_count / max(1, n)))
    rep_score = max(0.0, 1 - 2 * max(0.0, rep - 0.25))
    score = 0.4 * length_adequacy + 0.3 * filler_score + 0.3 * rep_score
    return {"word_count": n, "sentence_count": n_sent, "avg_sentence_length": round(n / n_sent, 1), "filler_count": filler_count, "fillers": fillers,
            "repetition_ratio": round(rep, 3), "readability_flesch": round(flesch, 1), "length_adequacy": round(length_adequacy, 3), "score": round(score, 4)}


def assemble_score(ml: dict, comm: dict, weights: ScoreWeights = SCORE_WEIGHTS) -> dict:
    p = ml["probabilities"]
    relevance = p.get("Relevant", 0) + 0.5 * p.get("Partially Relevant", 0)
    completeness = 0.7 * ml["concept_coverage"] + 0.3 * comm["length_adequacy"]
    comps = {"relevance": relevance, "concept_coverage": ml["concept_coverage"], "similarity": min(1.0, ml["similarity"]), "completeness": completeness, "communication": comm["score"]}
    w = weights.__dict__
    score = sum(w[k] * comps[k] for k in comps)
    why = [f"{k.replace('_', ' ').title()}: {comps[k]:.0%} x weight {w[k]:.2f} = {comps[k] * w[k]:.3f}" for k in comps]
    return {"components": {k: round(v, 4) for k, v in comps.items()}, "weights": w, "score": round(score, 4), "formula_lines": why}
