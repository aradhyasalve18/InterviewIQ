from app.interview.adaptive_engine import AdaptiveEngine
from app.nlp.resume_parser import parse_resume
from app.services.evaluation import evaluate
import pytest

CFG = {"target_role": "Full Stack Developer", "category": "mixed", "difficulty": "Adaptive", "duration_minutes": 30, "num_questions": 12, "answer_mode": "text"}


@pytest.fixture()
def setup(resume_bytes):
    eng = AdaptiveEngine()
    prof = parse_resume(resume_bytes, "r.pdf")["profile"]
    return eng, prof, eng.new_state(prof, dict(CFG))


def answer(eng, st, text):
    q = st.current
    ev = evaluate(q, text)
    eng.record_answer(st, q, text, ev)
    return q, ev


def test_first_question_is_resume_based_internship(setup):
    eng, prof, st = setup
    q = eng.select_next(st)
    assert q["question"] == "I noticed that you completed an internship at ABC Technologies. Can you explain what you worked on during your internship?"
    assert "answer" not in eng.public_question(q) and "expected_answer" not in eng.public_question(q)


def test_next_question_depends_on_answer(setup):
    eng, prof, st = setup
    eng.select_next(st)
    answer(eng, st, "I worked on the frontend of an expense management application using React.")
    assert st.last_focus == "frontend" and "React" in st.last_skills
    q2 = eng.select_next(st)
    assert q2["template_id"] == "RES_CONTRIB_001" and q2["question"].startswith("You mentioned frontend.")
    answer(eng, st, "I developed the dashboard and reusable components using functional components, props and hooks.")
    q3 = eng.select_next(st)
    assert q3["topic"] == "React" and q3["display"].startswith("You mentioned")   # technical follow-up driven by the answer's vocabulary


def test_no_repeats_and_streak_limit(setup):
    eng, prof, st = setup
    keys = []
    for _ in range(12):
        q = eng.select_next(st)
        if not q:
            break
        keys.append(q["key"])
        answer(eng, st, "React uses components and hooks like useState and useEffect for state and side effects")
    assert len(keys) == len(set(keys))
    topics = [r["topic"] for r in st.records]
    assert all(not (topics[i] == topics[i + 1] == topics[i + 2] == topics[i + 3] != "Resume") for i in range(len(topics) - 3))
    assert "HR" in topics                                       # mixed interviews keep a share of behavioural questions
    assert eng.should_finish(st) and st.finished


def test_difficulty_adapts_up_and_down(setup):
    eng, prof, st = setup
    st.config["category"] = "technical"
    start = st.level
    for _ in range(4):
        q = eng.select_next(st)
        answer(eng, st, " ".join(q["expected_answer"].split()))     # near-perfect answers
    assert st.level > start
    for _ in range(4):
        q = eng.select_next(st)
        answer(eng, st, "I am not sure, I do not know this")
    assert st.level < 2


def test_weak_answer_triggers_foundation_question(setup):
    eng, prof, st = setup
    st.config["category"] = "technical"; st.threads = []
    st.asked.append("REACT_003"); st.level = 1
    st.records.append({"seq": 1, "key": "REACT_003", "question_id": "REACT_003", "topic": "React", "difficulty": "Medium", "category": "Technical", "score": 0.1, "missed": ["side effects"], "matched": [], "question": "", "label": "Irrelevant", "coverage": 0, "eval": {}})
    st.last_topic = "React"
    q = eng.select_next(st)
    assert q["difficulty"] == "Easy" and q["topic"] == "React" and "foundation" in q["selection"]["bonuses"]


def test_hard_questions_need_prerequisite_topic_knowledge(setup):
    eng, prof, st = setup
    st.config["category"] = "technical"
    assert all(not (c["category"] == "Technical" and c["difficulty"] == "Hard") for c in eng._candidates(st))


def test_time_limit_finishes(setup):
    eng, prof, st = setup
    st.started_at -= 31 * 60
    assert eng.select_next(st) is None and st.finished


def test_hr_mode_starts_with_intro(setup):
    eng, prof, st = setup
    st.config["category"] = "hr"
    assert eng.select_next(st)["question_id"] == "HR_001"
