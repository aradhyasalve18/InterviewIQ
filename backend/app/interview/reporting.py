"""Builds the final report from the interview state (transparent aggregation, no hidden weighting)."""
from statistics import mean

from ..config import SCORE_WEIGHTS, THRESHOLDS
from ml_common.bank import load_questions

DISCLAIMER = ("This report is produced by classical NLP and a scikit-learn classifier trained on synthetic data. Scores are practice feedback, not an objective measure of ability, "
              "intelligence, confidence or employability. Concept matching is lexical (with alternative-term lists), so a correct answer in unusual wording may be under-scored.")


def _pct(x):
    return round(100 * x, 1)


def build_report(config: dict, records: list[dict], profile: dict, started_at: float, finished_at: float) -> dict:
    if not records:
        return {"overall_score": 0, "answered": 0, "note": "No answers were submitted.", "disclaimer": DISCLAIMER, "answers": [], "topics": [], "components": {}, "recommended": []}
    comp_keys = ["relevance", "concept_coverage", "similarity", "completeness", "communication"]
    comps = {k: _pct(mean(r["eval"]["components"][k] for r in records)) for k in comp_keys}
    by_topic: dict[str, list[float]] = {}
    for r in records:
        by_topic.setdefault(r["topic"], []).append(r["score"])
    topics = sorted(({"topic": t, "score": _pct(mean(v)), "questions": len(v)} for t, v in by_topic.items()), key=lambda x: -x["score"])
    strong = [t["topic"] for t in topics if t["score"] >= 60]
    weak = [t["topic"] for t in topics if t["score"] < 45]
    cat = lambda c: [r["score"] for r in records if r["category"] == c]  # noqa: E731
    skills_topics = set(profile.get("skills", []))
    resume_scores = [r["score"] for r in records if r["source"] == "resume"]
    tech = cat("Technical") + cat("Resume")
    comm = [r["eval"]["communication"] for r in records]
    all_missed: dict[str, int] = {}
    for r in records:
        for c in r["missed"]:
            all_missed[c] = all_missed.get(c, 0) + 1
    answered_ids = {r["question_id"] for r in records}
    rec = []
    weak_topics = weak or [t["topic"] for t in topics[-2:]]
    for q in sorted(load_questions(), key=lambda q: {"Easy": 0, "Medium": 1, "Hard": 2}[q["difficulty"]]):
        if q["topic"] in weak_topics and q["question_id"] not in answered_ids and not q.get("template"):
            rec.append({"question_id": q["question_id"], "question": q["question"], "topic": q["topic"], "difficulty": q["difficulty"], "why": f"Practice for {q['topic']} (lower scoring topic)"})
    for r in records:  # re-attempt questions with low scores
        if r["score"] < 0.45 and r["source"] == "bank":
            rec.insert(0, {"question_id": r["question_id"], "question": r["question"], "topic": r["topic"], "difficulty": r["difficulty"], "why": "You scored low here - revisit: " + ", ".join(r["missed"][:3])})
    seen, recs = set(), []
    for x in rec:
        if x["question_id"] not in seen:
            seen.add(x["question_id"]); recs.append(x)
    answers = []
    for r in records:
        e = r["eval"]
        bank = next((q for q in load_questions() if q["question_id"] == r["question_id"]), None)
        answers.append({
            "seq": r["seq"], "question": r["display"], "topic": r["topic"], "category": r["category"], "difficulty": r["difficulty"], "why_asked": r["reason"],
            "answer": r["answer"], "score": _pct(r["score"]), "predicted_relevance": e["label"], "probabilities": e["probabilities"], "similarity": _pct(e["similarity"]),
            "concept_coverage": _pct(e["concept_coverage"]), "matched_concepts": e["matched_concepts"], "missed_concepts": e["missed_concepts"], "components": {k: _pct(v) for k, v in e["components"].items()},
            "communication": e["communication"], "formula_lines": e["formula_lines"], "selection_breakdown": r["selection"],
            "reference_answer": bank["expected_answer"] if bank else "", "explanation": bank["explanation"] if bank else "", "misconceptions": bank["common_misconceptions"] if bank else [],
            "feedback": _feedback(e)})
    overall = _pct(mean(r["score"] for r in records))
    return {
        "overall_score": overall, "answered": len(records), "duration_s": int(finished_at - started_at), "config": config, "components": comps,
        "technical_knowledge": _pct(mean(tech)) if tech else None, "hr_score": _pct(mean(cat("HR"))) if cat("HR") else None, "resume_knowledge": _pct(mean(resume_scores)) if resume_scores else None,
        "topics": topics, "strong_topics": strong, "weak_topics": weak, "most_missed_concepts": sorted(all_missed.items(), key=lambda x: -x[1])[:8],
        "timeline": [{"seq": r["seq"], "score": _pct(r["score"]), "difficulty": r["difficulty"], "topic": r["topic"]} for r in records],
        "communication_summary": {"avg_words": round(mean(c["word_count"] for c in comm), 1), "avg_fillers": round(mean(c["filler_count"] for c in comm), 2), "avg_repetition": round(mean(c["repetition_ratio"] for c in comm), 3),
                                  "avg_readability": round(mean(c["readability_flesch"] for c in comm), 1), "note": "Rule-based text indicators only. They say nothing about confidence, honesty or personality."},
        "answers": answers, "recommended": recs[:8],
        "scoring": {"formula": "answer score = " + " + ".join(f"{v:.2f} x {k}" for k, v in SCORE_WEIGHTS.__dict__.items()), "weights": SCORE_WEIGHTS.__dict__,
                    "definitions": {"relevance": "classifier estimate: P(Relevant) + 0.5 x P(Partially Relevant)", "concept_coverage": "share of expected concepts found (alternative terms and lemmas accepted)",
                                    "similarity": "TF-IDF cosine similarity with the reference answer", "completeness": "0.7 x concept coverage + 0.3 x length adequacy", "communication": "0.4 length adequacy + 0.3 low fillers + 0.3 low repetition"},
                    "thresholds": {"strong": THRESHOLDS.strong, "weak": THRESHOLDS.weak}},
        "disclaimer": DISCLAIMER,
    }


def _feedback(e: dict) -> list[str]:
    out = []
    if e["matched_concepts"]:
        out.append("Good - you covered: " + ", ".join(e["matched_concepts"]) + ".")
    if e["missed_concepts"]:
        out.append("To strengthen this answer, also explain: " + ", ".join(e["missed_concepts"]) + ".")
    c = e["communication"]
    if c["word_count"] < 12:
        out.append("The answer was very short; add a concrete explanation or example.")
    if c["filler_count"] >= 3:
        out.append(f"Noticeable filler words ({c['filler_count']}); pausing briefly instead can sound clearer.")
    if c["repetition_ratio"] > 0.4:
        out.append("Several words were repeated; try varying your wording.")
    return out or ["Solid answer."]
