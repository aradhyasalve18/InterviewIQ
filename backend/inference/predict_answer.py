"""Standalone inference for the answer-relevance classifier (does NOT import training code).

Library use:
    from inference.predict_answer import predict_relevance, get_class_probabilities, evaluate_answer, get_answer_feedback
CLI use (from backend/):
    python inference/predict_answer.py --question-id REACT_003 --answer "useEffect runs side effects after render"
"""
import argparse
import json
import sys
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import joblib  # noqa: E402
import pandas as pd  # noqa: E402

from ml_common.bank import concepts_spec, question_index  # noqa: E402
from ml_common.features import FEATURE_NAMES  # noqa: E402  (needed so the pickled transformer can be rebuilt)
from ml_common.pipeline import INPUT_COLUMNS  # noqa: E402
from ml_common.text import coverage, concept_scores  # noqa: E402

MODEL_PATH = ROOT / "models" / "answer_classifier.pkl"
META_PATH = ROOT / "models" / "training_metadata.json"
_lock = threading.Lock()
_pipeline = None


class ModelNotFoundError(RuntimeError):
    pass


def load_model(force: bool = False):
    """Loads the pickled pipeline once (call at application start-up)."""
    global _pipeline
    with _lock:
        if _pipeline is None or force:
            if not MODEL_PATH.exists():
                raise ModelNotFoundError(f"Trained model not found at {MODEL_PATH}. Train it first:  cd backend && python training/generate_dataset.py && python training/train_model.py")
            _pipeline = joblib.load(MODEL_PATH)
    return _pipeline


def is_model_loaded() -> bool:
    return _pipeline is not None


def model_metadata() -> dict:
    return json.loads(META_PATH.read_text()) if META_PATH.exists() else {}


def _frame(question: str, answer: str, expected_answer: str, spec: str) -> pd.DataFrame:
    return pd.DataFrame([{"question": question, "answer": answer, "expected_answer": expected_answer, "concepts_spec": spec}])[INPUT_COLUMNS]


def _lookup(question: str):
    for q in question_index().values():
        if q["question"] == question:
            return q
    return None


def _predict(df: pd.DataFrame) -> dict:
    pipe = load_model()
    proba = pipe.predict_proba(df)[0]
    probs = {c: round(float(p), 4) for c, p in zip(pipe.classes_, proba)}
    return {"prediction": max(probs, key=probs.get), "probabilities": probs}


def get_class_probabilities(question: str, answer: str) -> dict:
    return predict_relevance(question, answer)["probabilities"]


def predict_relevance(question: str, answer: str) -> dict:
    """Free-text API: question text is matched to the bank; unknown questions fall back to using the question as the reference."""
    q = _lookup(question)
    if q:
        return _predict(_frame(question, answer, q["expected_answer"], concepts_spec(q)))
    return _predict(_frame(question, answer, question, ""))


def evaluate_question(q: dict, answer: str, extra_stems=None) -> dict:
    """Full model-based evaluation for a question dict (bank question or materialised resume question)."""
    spec = concepts_spec(q)
    df = _frame(q["question"], answer, q["expected_answer"], spec)
    out = _predict(df)
    sim = load_model().named_steps["prep"].named_transformers_["sim"]
    feats = dict(zip(FEATURE_NAMES, (sim.transform(df)[0] / (sim.scale or 1)).round(4).tolist()))
    sc = concept_scores(answer, spec, extra_stems)
    matched = [c for c, s in sc if s >= 0.66]
    out.update({
        "similarity": feats["cosine_similarity"], "concept_coverage": round(coverage(sc), 4), "keyword_coverage": feats["keyword_coverage"],
        "matched_concepts": matched, "missed_concepts": [c for c, s in sc if s < 0.66], "partial_concepts": [c for c, s in sc if 0.3 <= s < 0.66],
        "features": feats,
    })
    return out


def evaluate_answer(question_id: str, answer: str) -> dict:
    q = question_index().get(question_id)
    if not q:
        raise KeyError(f"Unknown question_id '{question_id}'")
    return {"question_id": question_id, **evaluate_question(q, answer)}


def get_answer_feedback(question_id: str, answer: str) -> dict:
    r = evaluate_answer(question_id, answer)
    lines = [f"Predicted relevance: {r['prediction']} (model probability {r['probabilities'][r['prediction']]:.0%}; this is a model estimate, not a guarantee)."]
    lines.append(f"Concept coverage: {len(r['matched_concepts'])}/{len(r['matched_concepts']) + len(r['missed_concepts'])} expected concepts found.")
    if r["matched_concepts"]:
        lines.append("Covered: " + ", ".join(r["matched_concepts"]) + ".")
    if r["missed_concepts"]:
        lines.append("Consider also explaining: " + ", ".join(r["missed_concepts"]) + ".")
    r["feedback"] = lines
    return r


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Run the trained answer classifier on one answer")
    ap.add_argument("--question-id", required=True)
    ap.add_argument("--answer", required=True)
    a = ap.parse_args()
    print(json.dumps(get_answer_feedback(a.question_id, a.answer), indent=2))
