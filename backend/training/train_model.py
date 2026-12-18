"""Trains and selects the answer-relevance classifier. Run:  python training/train_model.py

Protocol (no test-set peeking):
 1. Validate dataset (missing values, duplicates, class balance).
 2. Hold out an untouched stratified, group-aware test set (identical answer strings never straddle the split).
 3. Stage 1: compare every model/vectoriser configuration with stratified-group 5-fold CV on TRAIN only (macro F1 primary).
 4. Stage 2: re-run the top configurations over several predefined random seeds to measure stability.
 5. Select by mean CV macro F1 (tie-breaks: macro recall, lower std). Lock config + seed (seed = the one whose CV
    score is closest to the cross-seed median -- never chosen by test score).
 6. Refit on the whole training partition, evaluate ONCE on the test set, save pipeline + reports.
"""
import itertools
import json
import platform
import sys
import time
import warnings
from pathlib import Path

import joblib
import matplotlib
import numpy as np
import pandas as pd
import sklearn

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from sklearn.calibration import CalibratedClassifierCV  # noqa: E402
from sklearn.ensemble import RandomForestClassifier  # noqa: E402
from sklearn.linear_model import LogisticRegression  # noqa: E402
from sklearn.metrics import (accuracy_score, classification_report, confusion_matrix, f1_score,  # noqa: E402
                             precision_score, recall_score)
from sklearn.model_selection import GroupKFold, StratifiedGroupKFold, cross_validate  # noqa: E402
from sklearn.naive_bayes import ComplementNB, MultinomialNB  # noqa: E402
from sklearn.svm import LinearSVC  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from ml_common.pipeline import INPUT_COLUMNS, build_pipeline  # noqa: E402
from ml_common.text import normalize_text  # noqa: E402

warnings.filterwarnings("ignore")
DATA = ROOT / "datasets" / "interview_answers.csv"
MODELS, REPORTS = ROOT / "models", ROOT / "reports"
REPORTS.mkdir(exist_ok=True)
LABELS = ["Relevant", "Partially Relevant", "Irrelevant"]
SEEDS = [1, 7, 21, 42, 101]          # predefined, fixed in advance
SPLIT_SEED = 42                      # train/test partition seed (fixed in advance, independent of model scores)
SCORING = {"f1_macro": "f1_macro", "recall_macro": "recall_macro", "precision_macro": "precision_macro", "accuracy": "accuracy"}


def load_validate():
    df = pd.read_csv(DATA)
    info = {"rows": int(len(df)), "missing_values": int(df[["question", "candidate_answer", "expected_answer", "concepts_spec", "label"]].isna().sum().sum())}
    assert info["missing_values"] == 0, "dataset has missing values"
    info["duplicate_question_answer_pairs"] = int(df.duplicated(["question_id", "candidate_answer"]).sum())
    assert info["duplicate_question_answer_pairs"] == 0, "duplicate samples found"
    assert set(df["label"]) == set(LABELS), "unexpected labels"
    info["class_distribution"] = df["label"].value_counts().to_dict()
    info["topic_distribution"] = df["topic"].value_counts().to_dict()
    info["unique_questions"] = int(df["question_id"].nunique())
    info["unique_answers"] = int(df["candidate_answer"].nunique())
    info["imbalance_ratio_max_over_min"] = round(max(info["class_distribution"].values()) / min(info["class_distribution"].values()), 3)
    return df, info


def to_X(df):
    return pd.DataFrame({"question": df["question"], "answer": df["candidate_answer"], "expected_answer": df["expected_answer"], "concepts_spec": df["concepts_spec"]})[INPUT_COLUMNS]


def make_clf(name, params, seed):
    if name == "MultinomialNB":
        return MultinomialNB(alpha=params["alpha"])
    if name == "ComplementNB":
        return ComplementNB(alpha=params["alpha"])
    if name == "LogisticRegression":
        return LogisticRegression(C=params["C"], max_iter=2000, class_weight="balanced", random_state=seed)
    if name == "LinearSVC":
        return CalibratedClassifierCV(LinearSVC(C=params["C"], class_weight="balanced", random_state=seed), cv=3)
    if name == "RandomForest":
        return RandomForestClassifier(n_estimators=params["n"], class_weight="balanced", random_state=seed, n_jobs=-1)


def configs():
    out = []
    for ng, mf, sc in itertools.product([(1, 1), (1, 2)], [5000], [1.0, 3.0]):
        v = dict(ngram_range=ng, max_features=mf, sim_scale=sc)
        for a in (0.1, 1.0):
            out.append(("MultinomialNB", {"alpha": a}, v))
        out.append(("ComplementNB", {"alpha": 0.5}, v))
        for C in (1.0, 10.0):
            out.append(("LogisticRegression", {"C": C}, v))
            out.append(("LinearSVC", {"C": C}, v))
        out.append(("RandomForest", {"n": 100}, v))
    return out


_CACHE_PATH = REPORTS / ".cv_cache.pkl"
_CACHE = joblib.load(_CACHE_PATH) if _CACHE_PATH.exists() else {}


def cv_run(X, y, g, cfg, seed):
    """Deterministic CV with an on-disk cache so an interrupted run resumes instead of restarting."""
    key = (cfg_label(cfg), seed, len(X))
    if key not in _CACHE:
        _CACHE[key] = _cv_run(X, y, g, cfg, seed)
        joblib.dump(_CACHE, _CACHE_PATH)
    return _CACHE[key]


def _cv_run(X, y, g, cfg, seed):
    name, params, v = cfg
    pipe = build_pipeline(make_clf(name, params, seed), **v)
    cv = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=seed)
    r = cross_validate(pipe, X, y, groups=g, cv=cv, scoring=SCORING, n_jobs=1)
    return {k: float(np.mean(r["test_" + k])) for k in SCORING}, float(np.std(r["test_f1_macro"]))


def cfg_label(cfg):
    n, p, v = cfg
    return f"{n}({','.join(f'{k}={x}' for k, x in p.items())}) ngram={v['ngram_range']} maxfeat={v['max_features']} simscale={v['sim_scale']}"


def main():
    t0 = time.time()
    df, info = load_validate()
    print("Dataset:", json.dumps({k: v for k, v in info.items() if k != "topic_distribution"}, indent=1))
    X_all, y_all = to_X(df), df["label"].to_numpy()
    groups = df["candidate_answer"].map(normalize_text).to_numpy()     # identical/near-identical strings stay together
    # ---- untouched test partition (StratifiedGroupKFold fold 0 of 5 = ~20%) ----
    sgk = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=SPLIT_SEED)
    tr, te = next(sgk.split(X_all, y_all, groups))
    X_tr, y_tr, g_tr, X_te, y_te = X_all.iloc[tr], y_all[tr], groups[tr], X_all.iloc[te], y_all[te]
    assert not (set(g_tr) & set(groups[te])), "leakage: identical answer text in train and test"
    df.iloc[te].to_csv(ROOT / "datasets" / "test_split.csv", index=False)
    split_info = {"train_rows": len(tr), "test_rows": len(te), "train_class_distribution": pd.Series(y_tr).value_counts().to_dict(),
                  "test_class_distribution": pd.Series(y_te).value_counts().to_dict(), "shared_answer_strings_between_train_and_test": 0}
    print("Split:", split_info)

    # ---- Stage 1: all configs, one CV seed ----
    rows = []
    allc = configs()
    print(f"Stage 1: {len(allc)} configurations x 5-fold stratified-group CV on the training partition")
    for i, cfg in enumerate(allc, 1):
        m, sd = cv_run(X_tr, y_tr, g_tr, cfg, SPLIT_SEED)
        rows.append({"config": cfg_label(cfg), "model": cfg[0], "cv_macro_f1": m["f1_macro"], "cv_macro_f1_std_folds": sd, "cv_macro_recall": m["recall_macro"],
                     "cv_macro_precision": m["precision_macro"], "cv_accuracy": m["accuracy"], "_cfg": cfg})
        if i % 20 == 0:
            print(f"  {i}/{len(allc)} done ({time.time()-t0:.0f}s)")
    s1 = pd.DataFrame(rows).sort_values("cv_macro_f1", ascending=False).reset_index(drop=True)
    best_per_model = s1.groupby("model").head(1)

    # ---- Stage 2: stability across seeds for the top-5 overall + best of each model family ----
    finalists = pd.concat([s1.head(3), best_per_model]).drop_duplicates("config")
    stab = []
    print(f"Stage 2: {len(finalists)} finalists x seeds {SEEDS}")
    for _, r in finalists.iterrows():
        res = [cv_run(X_tr, y_tr, g_tr, r["_cfg"], s) for s in SEEDS]
        f1s = [m["f1_macro"] for m, _ in res]
        stab.append({"config": r["config"], "model": r["model"], "mean_cv_macro_f1": np.mean(f1s), "std_across_seeds": np.std(f1s),
                     "min_cv_macro_f1": np.min(f1s), "max_cv_macro_f1": np.max(f1s), "mean_cv_macro_recall": np.mean([m["recall_macro"] for m, _ in res]),
                     "mean_cv_accuracy": np.mean([m["accuracy"] for m, _ in res]), "per_seed_f1": dict(zip(SEEDS, np.round(f1s, 4))), "_cfg": r["_cfg"]})
    st = pd.DataFrame(stab).sort_values(["mean_cv_macro_f1", "mean_cv_macro_recall", "std_across_seeds"], ascending=[False, False, True]).reset_index(drop=True)
    best = st.iloc[0]
    cfg = best["_cfg"]
    per_seed = best["per_seed_f1"]
    median = float(np.median(list(per_seed.values())))
    chosen_seed = min(per_seed, key=lambda s: abs(per_seed[s] - median))       # representative seed, not the best one
    unstable = float(best["std_across_seeds"]) > 0.01
    print(f"Selected: {best['config']} | mean CV macro-F1={best['mean_cv_macro_f1']:.4f} +/- {best['std_across_seeds']:.4f} | seed={chosen_seed}")

    # ---- Final fit on whole training partition; ONE evaluation on the test set ----
    final = build_pipeline(make_clf(cfg[0], cfg[1], chosen_seed), **cfg[2]).fit(X_tr, y_tr)
    pred = final.predict(X_te)
    labs = [l for l in LABELS if l in set(y_te)]
    test = {"accuracy": accuracy_score(y_te, pred), "macro_precision": precision_score(y_te, pred, average="macro"), "macro_recall": recall_score(y_te, pred, average="macro"),
            "macro_f1": f1_score(y_te, pred, average="macro"), "weighted_f1": f1_score(y_te, pred, average="weighted")}
    test = {k: round(float(v), 4) for k, v in test.items()}
    report_txt = classification_report(y_te, pred, labels=labs, digits=4)
    report_dict = classification_report(y_te, pred, labels=labs, output_dict=True)
    cm = confusion_matrix(y_te, pred, labels=labs)
    print("\nTEST (evaluated once):", test, "\n", report_txt, cm)

    # ---- Diagnostic (NOT used for selection): generalisation to questions never seen in training ----
    gkf = GroupKFold(n_splits=5)
    qg = df["question_id"].to_numpy()
    dtr, dte = next(gkf.split(X_all, y_all, qg))
    diag_pipe = build_pipeline(make_clf(cfg[0], cfg[1], chosen_seed), **cfg[2]).fit(X_all.iloc[dtr], y_all[dtr])
    dp = diag_pipe.predict(X_all.iloc[dte])
    unseen = {"held_out_questions": int(len(set(qg[dte]))), "macro_f1": round(float(f1_score(y_all[dte], dp, average="macro")), 4), "accuracy": round(float(accuracy_score(y_all[dte], dp)), 4)}
    print("Diagnostic - unseen questions:", unseen)

    # ---- Save ----
    MODELS.mkdir(exist_ok=True); REPORTS.mkdir(exist_ok=True)
    joblib.dump(final, MODELS / "answer_classifier.pkl", compress=3)
    s1.drop(columns="_cfg").to_csv(REPORTS / "model_comparison_stage1.csv", index=False)
    st.drop(columns=["_cfg", "per_seed_f1"]).assign(per_seed_f1=st["per_seed_f1"].map(json.dumps)).to_csv(REPORTS / "model_comparison_seed_stability.csv", index=False)
    (REPORTS / "classification_report.txt").write_text(report_txt)
    fig, ax = plt.subplots(figsize=(5.5, 4.6))
    ax.imshow(cm, cmap="Purples")
    ax.set_xticks(range(len(labs)), labs, rotation=20); ax.set_yticks(range(len(labs)), labs)
    for i, j in itertools.product(range(len(labs)), repeat=2):
        ax.text(j, i, cm[i, j], ha="center", va="center", color="white" if cm[i, j] > cm.max() / 2 else "black")
    ax.set_xlabel("Predicted"); ax.set_ylabel("True"); ax.set_title("Confusion matrix (held-out test set)")
    fig.tight_layout(); fig.savefig(REPORTS / "confusion_matrix.png", dpi=140); plt.close(fig)
    meta = {"model_name": cfg[0], "classifier_params": cfg[1], "vectoriser": {"ngram_range": list(cfg[2]["ngram_range"]), "max_features": cfg[2]["max_features"], "sim_feature_scale": cfg[2]["sim_scale"]},
            "selected_random_seed": int(chosen_seed), "seeds_tested": SEEDS, "split_seed": SPLIT_SEED, "selection_metric": "cross-validated macro F1 (training partition only)",
            "cv_macro_f1_mean_over_seeds": round(float(best["mean_cv_macro_f1"]), 4), "cv_macro_f1_std_over_seeds": round(float(best["std_across_seeds"]), 4),
            "cv_per_seed_macro_f1": {str(k): float(v) for k, v in per_seed.items()}, "cv_macro_recall": round(float(best["mean_cv_macro_recall"]), 4), "cv_accuracy": round(float(best["mean_cv_accuracy"]), 4),
            "unstable": unstable, "test_metrics": test, "test_per_class": {k: {m: round(float(x), 4) for m, x in v.items()} for k, v in report_dict.items() if k in labs},
            "confusion_matrix": {"labels": labs, "matrix": cm.tolist()}, "diagnostic_unseen_questions": unseen, "dataset": info, "split": split_info,
            "labels": LABELS, "input_columns": INPUT_COLUMNS, "dataset_is_synthetic": True, "library_versions": {"python": platform.python_version(), "scikit-learn": sklearn.__version__, "numpy": np.__version__, "pandas": pd.__version__},
            "trained_in_seconds": round(time.time() - t0, 1)}
    (MODELS / "training_metadata.json").write_text(json.dumps(meta, indent=2))
    write_report(meta, s1, st, report_txt)
    print(f"\nSaved {MODELS/'answer_classifier.pkl'}  ({time.time()-t0:.0f}s)")


def write_report(meta, s1, st, report_txt):
    t = meta["test_metrics"]
    md = ["# Model Evaluation Report", "", "_Auto-generated by `training/train_model.py`. All numbers below were produced by the training run (nothing is hand-written)._", "",
          "> **The dataset is synthetic** (programmatically composed from the question bank). Scores show how well the classifier reproduces the labelling rule on synthetic answers, **not** accuracy on real candidates.", "",
          "## Dataset", f"- Rows: {meta['dataset']['rows']}  | questions: {meta['dataset']['unique_questions']}  | unique answers: {meta['dataset']['unique_answers']}",
          f"- Class distribution: {meta['dataset']['class_distribution']}", f"- Train/test split: {meta['split']['train_rows']} / {meta['split']['test_rows']} (stratified, group-aware; shared answer strings = 0)", "",
          "## Selection protocol", "Stage 1 compared every configuration with 5-fold stratified-group CV on the training partition. Stage 2 re-ran the finalists over seeds "
          f"{meta['seeds_tested']} to check stability. Selection metric: mean CV macro F1 (ties: macro recall, lower std). The seed was chosen as the one closest to the median CV score, **not** by test score.", "",
          "### Stage 1 - top 12 configurations (seed 42)", "", "| Rank | Configuration | CV macro F1 | CV macro recall | CV accuracy |", "|---|---|---|---|---|"]
    for i, r in s1.head(12).iterrows():
        md.append(f"| {i+1} | {r['config']} | {r['cv_macro_f1']:.4f} | {r['cv_macro_recall']:.4f} | {r['cv_accuracy']:.4f} |")
    md += ["", "### Best configuration of each algorithm family (stage 1)", "", "| Model | CV macro F1 | Configuration |", "|---|---|---|"]
    for _, r in s1.groupby("model").head(1).iterrows():
        md.append(f"| {r['model']} | {r['cv_macro_f1']:.4f} | {r['config']} |")
    md += ["", "### Stage 2 - stability across seeds", "", "| Configuration | Mean CV macro F1 | Std across seeds | Min | Max |", "|---|---|---|---|---|"]
    for _, r in st.iterrows():
        md.append(f"| {r['config']} | {r['mean_cv_macro_f1']:.4f} | {r['std_across_seeds']:.4f} | {r['min_cv_macro_f1']:.4f} | {r['max_cv_macro_f1']:.4f} |")
    md += ["", f"Instability flag (std > 0.01): **{meta['unstable']}**", "", "## Selected model", f"- Model: **{meta['model_name']}** {meta['classifier_params']}", f"- Vectoriser: {meta['vectoriser']}",
           f"- Locked random seed: **{meta['selected_random_seed']}**", f"- CV macro F1: {meta['cv_macro_f1_mean_over_seeds']} +/- {meta['cv_macro_f1_std_over_seeds']}", "",
           "## Held-out test set (evaluated once)", f"- Accuracy {t['accuracy']} | Macro precision {t['macro_precision']} | Macro recall {t['macro_recall']} | **Macro F1 {t['macro_f1']}** | Weighted F1 {t['weighted_f1']}", "",
           "```", report_txt, "```", "![Confusion matrix](confusion_matrix.png)", "", "## Diagnostic: unseen questions (not used for selection)",
           f"Trained without {meta['diagnostic_unseen_questions']['held_out_questions']} questions, tested on them: macro F1 {meta['diagnostic_unseen_questions']['macro_f1']}, accuracy {meta['diagnostic_unseen_questions']['accuracy']}.", ""]
    (REPORTS / "evaluation_report.md").write_text("\n".join(md))


if __name__ == "__main__":
    main()
