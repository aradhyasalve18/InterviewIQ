"""Central, documented configuration (weights and thresholds are explained in the README)."""
import os
from dataclasses import dataclass, field
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]

_env = BASE_DIR / ".env"          # minimal .env loader (no extra dependency)
if _env.exists():
    for _l in _env.read_text().splitlines():
        if "=" in _l and not _l.strip().startswith("#"):
            _k, _v = _l.split("=", 1)
            os.environ.setdefault(_k.strip(), _v.split(" #")[0].strip())
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{BASE_DIR / 'interview_coach.db'}")
CORS_ORIGINS = [o.strip() for o in os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",")]
SPACY_MODEL = os.getenv("SPACY_MODEL", "en_core_web_sm")
WHISPER_MODEL = os.getenv("WHISPER_MODEL", "base.en")          # tiny.en | base.en | small.en ...
WHISPER_MODEL_DIR = os.getenv("WHISPER_MODEL_DIR", str(BASE_DIR / "models" / "whisper"))
MAX_RESUME_MB = int(os.getenv("MAX_RESUME_MB", "8"))
MAX_AUDIO_MB = int(os.getenv("MAX_AUDIO_MB", "15"))
MAX_ANSWER_CHARS = 4000


@dataclass(frozen=True)
class ScoreWeights:
    """Answer score = sum(weight * component), each component in [0,1]. Weights sum to 1."""
    relevance: float = 0.30      # P(Relevant) + 0.5 * P(Partially Relevant)  (classifier estimate)
    concept_coverage: float = 0.30
    similarity: float = 0.15     # TF-IDF cosine with the reference answer
    completeness: float = 0.10
    communication: float = 0.15  # rule-based indicators (length, fillers, repetition, sentence structure)


@dataclass(frozen=True)
class SelectionWeights:
    """Question Selection Score = sum(weight * part) + bonuses (see adaptive_engine.py)."""
    topic: float = 0.25
    resume: float = 0.20
    prev_answer: float = 0.25
    difficulty: float = 0.20
    unasked: float = 0.10
    followup_bonus: float = 0.15     # question is a graph follow-up of the last one after a decent answer
    foundation_bonus: float = 0.25   # weak answer -> prerequisite / easier question on the same topic
    clarify_bonus: float = 0.20      # question covers a concept the candidate just missed
    hr_balance_bonus: float = 0.50   # mixed interviews: keep ~25% HR questions
    streak_penalty: float = 0.30
    depth_penalty: float = 0.50      # too many consecutive resume follow-ups in one thread


@dataclass(frozen=True)
class EngineThresholds:
    strong: float = 0.65             # smoothed score >= strong -> raise difficulty level
    weak: float = 0.35               # smoothed score <  weak   -> lower difficulty level
    window: int = 2                  # answers averaged (since the last level change) before the level may move
    max_topic_streak: int = 3        # max consecutive questions on one topic
    max_followup_depth: int = 3      # max consecutive resume follow-ups in one thread
    prereq_min_score: float = 0.45   # a Hard question needs one answered question on the topic with >= this score
    coverage_threshold: float = 0.66


SCORE_WEIGHTS = ScoreWeights()
SELECTION_WEIGHTS = SelectionWeights()
THRESHOLDS = EngineThresholds()

ROLE_TOPICS = {
    "Full Stack Developer": ["React", "JavaScript", "Node.js", "Express.js", "MongoDB", "REST APIs", "HTML/CSS", "SQL"],
    "Frontend Developer": ["React", "JavaScript", "HTML/CSS", "REST APIs"],
    "Backend Developer": ["Node.js", "Express.js", "MongoDB", "SQL", "REST APIs", "DBMS", "Python", "Java"],
    "Software Engineer": ["Data Structures and Algorithms", "OOP", "DBMS", "Operating Systems", "Computer Networks", "Java", "Python", "C++"],
    "Java Developer": ["Java", "OOP", "SQL", "DBMS", "Data Structures and Algorithms"],
    "Python Developer": ["Python", "SQL", "DBMS", "Data Structures and Algorithms", "REST APIs"],
}
