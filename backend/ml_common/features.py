"""Question-aware numeric features appended to TF-IDF inside the sklearn Pipeline."""
import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.feature_extraction.text import TfidfVectorizer

from .text import concept_scores, coverage, normalize_tokens, phrase_tokens, parse_spec, tokenize_norm

FEATURE_NAMES = ["cosine_similarity", "concept_coverage", "concept_soft_score", "keyword_coverage", "length", "question_overlap"]


class SimilarityFeatures(BaseEstimator, TransformerMixin):
    """Fits its own TF-IDF on (expected answers + answers) and emits 6 bounded features per row."""

    def __init__(self, scale: float = 1.0):
        self.scale = scale

    def fit(self, X, y=None):
        X = pd.DataFrame(X)
        self.tfidf_ = TfidfVectorizer(tokenizer=tokenize_norm, lowercase=False, token_pattern=None,
                                      ngram_range=(1, 2), sublinear_tf=True)
        self.tfidf_.fit(list(X["expected_answer"]) + list(X["answer"]))
        return self

    def transform(self, X):
        X = pd.DataFrame(X)
        a = self.tfidf_.transform(X["answer"])
        e = self.tfidf_.transform(X["expected_answer"])
        cos = np.asarray(a.multiply(e).sum(axis=1)).ravel()
        rows = []
        for q, ans, spec in zip(X["question"], X["answer"], X["concepts_spec"]):
            sc = concept_scores(ans, spec)
            cov = coverage(sc)
            soft = float(np.mean([s for _, s in sc])) if sc else 0.0
            ans_set = set(normalize_tokens(ans, drop_stop=False))
            kw = {t for c, phrases in parse_spec(spec) for t in phrase_tokens(phrases[0])}
            kwc = sum(t in ans_set for t in kw) / len(kw) if kw else 0.0
            qt = set(normalize_tokens(q))
            qo = len(qt & ans_set) / len(qt) if qt else 0.0
            ln = min(1.0, len(ans.split()) / 80.0)
            rows.append([0.0, cov, soft, kwc, ln, qo])
        M = np.array(rows, dtype=float)
        M[:, 0] = np.clip(cos, 0, 1)
        return M * self.scale

    def get_feature_names_out(self, input_features=None):
        return np.array(FEATURE_NAMES)
