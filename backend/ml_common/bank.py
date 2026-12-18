"""Question-bank loader shared by training, inference and the backend."""
import json
from functools import lru_cache
from pathlib import Path

BANK_PATH = Path(__file__).resolve().parents[1] / "question_bank" / "questions.json"


@lru_cache(maxsize=1)
def load_questions(path: str | None = None) -> list[dict]:
    with open(path or BANK_PATH, encoding="utf-8") as f:
        return json.load(f)


def question_index() -> dict:
    return {q["question_id"]: q for q in load_questions()}


def concepts_spec(q: dict) -> str:
    alts = q.get("alternative_terminology", {})
    return ";;".join("|".join([c] + alts.get(c, [])) for c in q["expected_concepts"])
