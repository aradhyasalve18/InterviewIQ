"""Re-scores the SAVED pipeline on the saved held-out split (datasets/test_split.csv). Does not retrain or select anything.
Run:  python training/evaluate_model.py"""
import sys
from pathlib import Path

import pandas as pd
from sklearn.metrics import classification_report, f1_score

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from inference import predict_answer  # noqa: E402
from ml_common.pipeline import INPUT_COLUMNS  # noqa: E402

df = pd.read_csv(ROOT / "datasets" / "test_split.csv")
X = pd.DataFrame({"question": df["question"], "answer": df["candidate_answer"], "expected_answer": df["expected_answer"], "concepts_spec": df["concepts_spec"]})[INPUT_COLUMNS]
pred = predict_answer.load_model().predict(X)
print(classification_report(df["label"], pred, digits=4))
print("macro F1:", round(f1_score(df["label"], pred, average="macro"), 4))
print("Errors:")
print(df.assign(pred=pred)[df["label"] != pred][["question_id", "label", "pred", "candidate_answer"]].head(10).to_string())
