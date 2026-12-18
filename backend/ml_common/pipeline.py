from sklearn.compose import ColumnTransformer
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import Pipeline

from .features import SimilarityFeatures
from .text import tokenize_norm

INPUT_COLUMNS = ["question", "answer", "expected_answer", "concepts_spec"]


def build_pipeline(clf, ngram_range=(1, 2), max_features=5000, sim_scale=1.0) -> Pipeline:
    prep = ColumnTransformer([
        ("tfidf", TfidfVectorizer(tokenizer=tokenize_norm, lowercase=False, token_pattern=None,
                                  ngram_range=ngram_range, max_features=max_features, sublinear_tf=True), "answer"),
        ("sim", SimilarityFeatures(scale=sim_scale), INPUT_COLUMNS),
    ])
    return Pipeline([("prep", prep), ("clf", clf)])
