from app.nlp.pipeline import clean_text, get_nlp
from app.nlp.resume_parser import ResumeError, extract_text, parse_resume
from ml_common.features import SimilarityFeatures
from ml_common.text import concept_scores, coverage, normalize_tokens, stem
import pandas as pd
import pytest


def test_preprocessing_tokens_and_stemming():
    assert normalize_tokens("The components are using hooks") == ["component", "us", "hook"]
    assert stem("uses") == stem("use") == stem("using") == stem("used")
    assert "c++" in normalize_tokens("I know C++ and Java")


def test_clean_text():
    assert clean_text("exam-\nple   text\n\n\n\nnext") == "example text\n\nnext"


def test_spacy_pipeline_stages():
    r = get_nlp().analyze("I built a dashboard using React and Node.js at ABC Technologies. It was fun.")
    assert len(r["sentences"]) == 2
    assert {"React", "Node.js"} <= set(r["skills"])                 # custom PhraseMatcher dictionary
    assert r["lemmas"] and "the" not in r["lemmas"]               # stop words removed
    assert r["pos_counts"] or get_nlp().model_name == "blank-fallback"


def test_concept_matching_accepts_alternative_terminology():
    spec = "JavaScript library|library;;components|component;;virtual DOM|vdom"
    sc = concept_scores("React is a library made of reusable component pieces", spec)
    assert coverage(sc) == pytest.approx(2 / 3)
    assert dict(concept_scores("It uses a VDOM", spec))["virtual DOM"] == 1.0


def test_tfidf_cosine_feature_orders_similarity():
    df = pd.DataFrame({"question": ["q"] * 2, "answer": ["react library components virtual dom", "i like cricket and pizza"], "expected_answer": ["react library components virtual dom"] * 2, "concepts_spec": ["react"] * 2})
    f = SimilarityFeatures().fit(df).transform(df)
    assert f[0, 0] > 0.9 and f[1, 0] < 0.1


def test_resume_extraction_and_entities(resume_bytes):
    r = parse_resume(resume_bytes, "r.pdf")
    p = r["profile"]
    assert p["name"] == "Aarav Mehta" and p["email"].endswith("example.com")
    assert {"React", "Node.js", "MongoDB", "Java", "Python"} <= set(p["skills"])
    exp = p["experience"][0]
    assert exp["organization"] == "ABC Technologies" and "Intern" in exp["role"] and exp["is_internship"]
    assert [x["name"] for x in p["projects"]][0] == "Expense Tracker"
    assert {"React", "MongoDB", "Node.js"} <= set(p["projects"][0]["technologies"])
    assert p["education"] and p["certifications"]


def test_resume_errors():
    with pytest.raises(ResumeError):
        extract_text(b"%PDF-broken", "x.pdf")
    with pytest.raises(ResumeError):
        extract_text(b"hello", "x.txt")
