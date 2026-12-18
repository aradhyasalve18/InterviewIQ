import json
import pytest
from inference import predict_answer as pa


def test_model_file_exists_and_loads_once():
    p1 = pa.load_model()
    assert pa.MODEL_PATH.exists() and p1 is pa.load_model()
    assert set(p1.classes_) == {"Relevant", "Partially Relevant", "Irrelevant"}


def test_pipeline_contains_fitted_tfidf():
    prep = pa.load_model().named_steps["prep"]
    assert hasattr(prep.named_transformers_["tfidf"], "vocabulary_") and len(prep.named_transformers_["tfidf"].vocabulary_) > 100


def test_predictions_follow_answer_quality():
    good = pa.evaluate_answer("REACT_003", "useEffect runs side effects like data fetching after render and a dependency array controls when it re-runs")
    bad = pa.evaluate_answer("REACT_003", "I like playing cricket on weekends")
    assert good["prediction"] == "Relevant" and bad["prediction"] == "Irrelevant"
    assert abs(sum(good["probabilities"].values()) - 1) < 1e-3
    assert good["similarity"] > bad["similarity"] and good["concept_coverage"] > bad["concept_coverage"]


def test_free_text_api_and_feedback():
    assert pa.predict_relevance("What is React?", "asdf")["prediction"] in pa.load_model().classes_
    assert set(pa.get_class_probabilities("What is React?", "React is a JavaScript library for UI components with a virtual DOM")) == set(pa.load_model().classes_)
    fb = pa.get_answer_feedback("DBMS_004", "atomicity and durability")
    assert fb["missed_concepts"] and fb["feedback"]
    with pytest.raises(KeyError):
        pa.evaluate_answer("NOPE_1", "x")


def test_training_metadata_is_real():
    meta = json.loads(pa.META_PATH.read_text())
    assert meta["dataset_is_synthetic"] and 0 < meta["test_metrics"]["macro_f1"] <= 1 and meta["selected_random_seed"] in meta["seeds_tested"]


def test_missing_model_gives_clear_error(monkeypatch, tmp_path):
    monkeypatch.setattr(pa, "MODEL_PATH", tmp_path / "none.pkl"); monkeypatch.setattr(pa, "_pipeline", None)
    with pytest.raises(pa.ModelNotFoundError, match="train_model.py"):
        pa.load_model()
