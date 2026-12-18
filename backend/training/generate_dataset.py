"""Generates the SYNTHETIC labelled dataset datasets/interview_answers.csv.

IMPORTANT: this data is synthetic. Candidate answers are composed programmatically from each
question's concept statements using controlled templates (paraphrase through alternative
terminology, fillers, imperfect grammar, short/detailed styles, misconceptions, off-topic text).
It does NOT represent real interview performance.

Label definition (verified after generation with the concept matcher):
  Relevant            >= 70% of expected concepts are stated
  Partially Relevant  some, but < 70% of expected concepts are stated
  Irrelevant          (almost) none of the expected concepts: generic non-answers, answers to another
                      question/topic, or an incorrect/misconceived statement.

Run:  python training/generate_dataset.py [--seed 42]
"""
import argparse
import math
import random
import re
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from ml_common.bank import concepts_spec, load_questions  # noqa: E402
from ml_common.text import concept_scores, coverage, normalize_tokens  # noqa: E402

LEADS = ["", "", "", "I think ", "Basically, ", "In my understanding, ", "So, ", "As far as I know, ", "I would say ", "Well, ", "From what I studied, "]
JOINS = [". ", ". ", ". ", ". Also, ", ". Additionally, ", ", and ", "; ", ". Then ", ". Moreover, ", ". Another point is that "]
FLUFF = ["I learned this in my third semester and it was quite interesting.", "I have used this in a couple of college assignments.",
         "It is asked quite often in interviews I think.", "My friend explained this to me once during a project.",
         "I also practised this on a coding website last month.", "There are many tutorials about this on YouTube.",
         "This topic is important for every software developer.", "I like working with this because it is practical."]
FILLERS = ["um", "uh", "like", "you know", "basically", "actually", "I mean"]
GENERIC = ["I am not sure about this, I have not studied this topic properly.", "I do not know the answer to this question.",
           "Sorry, could you please repeat the question? I could not understand it.", "I think it depends on many things and I cannot say exactly.",
           "I have never worked on this so I cannot explain it.", "It is a very good question, I will need some time to think about it.",
           "I would prefer to skip this one if that is okay.", "Not sure, maybe it is something related to computers.",
           "I like to play cricket and watch movies in my free time.", "The weather has been really nice this week and I enjoyed the walk to college.",
           "I want to become a successful professional with a good salary.", "Honestly I just copy code from the internet whenever I get stuck.",
           "My favourite subject is mathematics but I cannot answer this one.", "That is a standard thing everyone knows, so I will not explain it.",
           "It is used in many companies and is very popular these days.", "I read about it once but I forgot all the details."]
ARTICLES = re.compile(r"\b(a|an|the)\b ", re.I)
SAMPLES = {"org": ["ABC Technologies", "Infosys Springboard", "Zenith Software", "CloudNova Labs"], "project": ["Expense Tracker", "Library Manager", "ChatApp", "Portfolio Builder"],
           "focus_lead": ["You mentioned the frontend. ", "You mentioned the backend. ", "", "You mentioned the dashboard. "],
           "context": ["your work at ABC Technologies", "your Expense Tracker project", "the ChatApp project"], "tech": ["React", "MongoDB", "Node.js", "Python"],
           "cert": ["AWS Cloud Practitioner", "Python for Data Science"]}


def fill(rng, text):
    return re.sub(r"\{(\w+)\}", lambda m: rng.choice(SAMPLES.get(m.group(1), [m.group(1)])), text)


def sub_alt(rng, p):
    st = p["statement"]
    if p["alts"] and rng.random() < 0.5:
        alt = rng.choice(p["alts"])
        pat = re.compile(re.escape(p["concept"]), re.I)
        if pat.search(st):
            return pat.sub(alt, st, count=1)
    return st


def compose(rng, parts, style):
    parts = list(parts)
    rng.shuffle(parts) if rng.random() < 0.5 else None
    if style == "short":
        return rng.choice(["It is about ", "Mainly ", "", "Key points: "]) + ", ".join(p["alts"][0] if p["alts"] and rng.random() < .3 else p["concept"] for p in parts)
    text = rng.choice(LEADS)
    first = True
    for p in parts:
        st = sub_alt(rng, p)
        if not first:
            st = st if st[:2].isupper() or st.split()[0].isupper() else st[0].lower() + st[1:]
            text += rng.choice(JOINS)
        text += st
        first = False
    text += "."
    if style == "casual":
        w = text.split()
        for _ in range(rng.randint(1, 3)):
            w.insert(rng.randint(1, len(w) - 1), rng.choice(FILLERS) + ("," if rng.random() < .5 else ""))
        text = " ".join(w)
    elif style == "imperfect":
        text = ARTICLES.sub(lambda m: "" if rng.random() < .6 else m.group(0), text).lower()
        text = re.sub(r"[.,;]", "" if rng.random() < .5 else ",", text)
    elif style == "detailed":
        text += " " + " ".join(rng.sample(FLUFF, 2)) + " " + rng.choice(["This is commonly used in real projects.", "In practice it affects how we design applications."])
    elif style == "fluff":
        text += " " + rng.choice(FLUFF)
    return text.strip()


def jaccard(a, b):
    a, b = set(a), set(b)
    return len(a & b) / len(a | b) if a | b else 1.0


def main(seed=42):
    rng = random.Random(seed)
    qs = load_questions()
    by_topic = {}
    for q in qs:
        by_topic.setdefault(q["topic"], []).append(q)
    rows, dropped = [], 0
    for q in qs:
        n = len(q["points"])
        spec = concepts_spec(q)
        qtext = fill(rng, q["question"])
        cands = []
        n_rel_min, n_part_max = math.ceil(0.7 * n), math.ceil(0.7 * n) - 1

        def add(label, style, text, kind):
            cands.append((label, style, text, kind))

        for i in range(6):  # Relevant: >=70% concepts
            k = rng.randint(n_rel_min, n)
            style = rng.choice(["standard", "casual", "imperfect", "short", "detailed", "standard", "fluff"])
            add("Relevant", style, compose(rng, rng.sample(q["points"], k), style), "correct" if k == n else "mostly-correct")
        for i in range(5):  # Partial
            k = rng.randint(1, n_part_max)
            style = rng.choice(["standard", "casual", "imperfect", "short", "fluff"])
            t = compose(rng, rng.sample(q["points"], k), style)
            if rng.random() < .3:
                t += rng.choice([". ", ", but "]) + q["common_misconceptions"][0][0].lower() + q["common_misconceptions"][0][1:]
            add("Partially Relevant", style, t, "incomplete")
        kinds = ["generic", "other_topic", "other_topic", "same_topic", "same_topic", "misconception"]
        for kind in kinds[:5]:
            kind = rng.choice(kinds)
            if kind == "generic":
                t = rng.choice(GENERIC)
                if rng.random() < .4:
                    t = rng.choice(LEADS) + t
            elif kind == "misconception":
                t = rng.choice(LEADS) + q["common_misconceptions"][0]
            else:
                pool = [o for o in qs if o["question_id"] != q["question_id"] and ((o["topic"] == q["topic"]) == (kind == "same_topic")) and not o.get("template")]
                pool = pool or [o for o in qs if o["topic"] != q["topic"] and not o.get("template")]
                o = rng.choice(pool)
                st = rng.choice(["standard", "casual", "short"])
                t = compose(rng, rng.sample(o["points"], rng.randint(max(1, len(o["points"]) - 2), len(o["points"]))), st)
            add("Irrelevant", kind, t, kind)
        seen, kept = [], []
        for label, style, text, kind in cands:
            toks = normalize_tokens(text)
            if any(jaccard(toks, s) >= 0.85 for s in seen):
                dropped += 1
                continue
            sc = concept_scores(text, spec)
            cov = coverage(sc)
            ok = (label == "Relevant" and cov >= 0.7) or (label == "Partially Relevant" and 0 < cov < 0.7) or (label == "Irrelevant" and cov <= 0.25)
            if not ok:  # label validation: drop examples whose measured coverage contradicts the label
                dropped += 1
                continue
            seen.append(toks)
            kept.append((label, style, text, kind, [c for c, s in sc if s >= 0.66], cov))
        for label, style, text, kind, detected, cov in kept:
            rows.append({"question_id": q["question_id"], "question": qtext, "topic": q["topic"], "category": q["category"],
                         "expected_answer": q["expected_answer"], "candidate_answer": text,
                         "expected_concepts": ";;".join(q["expected_concepts"]), "concepts_spec": spec,
                         "detected_concepts": ";;".join(detected), "concept_coverage": round(cov, 3),
                         "answer_style": style if label != "Irrelevant" else kind, "label": label})
    df = pd.DataFrame(rows).drop_duplicates(subset=["question_id", "candidate_answer"]).reset_index(drop=True)
    df.insert(0, "example_id", [f"EX{i:05d}" for i in range(1, len(df) + 1)])
    out = ROOT / "datasets" / "interview_answers.csv"
    df.to_csv(out, index=False)
    print(f"Wrote {len(df)} rows to {out} (dropped {dropped} duplicates / label-validation failures)")
    print(df["label"].value_counts().to_string())
    print("Unique candidate answers:", df["candidate_answer"].nunique(), "| topics:", df["topic"].nunique())


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=42)
    a = ap.parse_args()
    main(a.seed)
