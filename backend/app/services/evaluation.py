"""Glue: NLP pipeline + trained classifier + rule-based indicators -> one structured evaluation."""
from ..nlp.answer_analysis import assemble_score, communication_indicators
from ..nlp.pipeline import get_nlp
from inference import predict_answer
from ml_common.text import stem


def evaluate(question: dict, answer: str) -> dict:
    nlp = get_nlp()
    trace = nlp.analyze(answer)
    extra = {stem(l) for l in trace["lemmas"]}
    ml = predict_answer.evaluate_question(question, answer, extra_stems=extra)
    comm = communication_indicators(answer, trace["sentences"], len(question["expected_answer"].split()))
    sc = assemble_score(ml, comm)
    return {
        "label": ml["prediction"], "probabilities": ml["probabilities"], "similarity": ml["similarity"], "concept_coverage": ml["concept_coverage"],
        "keyword_coverage": ml["keyword_coverage"], "matched_concepts": ml["matched_concepts"], "missed_concepts": ml["missed_concepts"], "partial_concepts": ml["partial_concepts"],
        "communication": comm, "components": sc["components"], "weights": sc["weights"], "score": sc["score"], "formula_lines": sc["formula_lines"],
        "completeness": round(sc["components"]["completeness"], 4),
        "nlp": {"sentences": len(trace["sentences"]), "tokens": trace["token_count"], "lemmas": trace["lemmas"][:40], "pos_counts": trace["pos_counts"], "entities": trace["entities"][:10],
                "skills": trace["skills"], "focus_terms": trace["focus_terms"], "noun_chunks": trace["noun_chunks"][:8]},
    }
