from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from ..config import DATABASE_URL

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {})
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    """Creates all tables (idempotent initialisation script) and seeds the question table."""
    from ..models import db_models  # noqa: F401
    Base.metadata.create_all(engine)
    from ml_common.bank import load_questions
    with SessionLocal() as db:
        have = {r[0] for r in db.query(db_models.QuestionRow.question_id).all()}
        for q in load_questions():
            if q["question_id"] not in have:
                db.add(db_models.QuestionRow(question_id=q["question_id"], topic=q["topic"], category=q["category"], difficulty=q["difficulty"], text=q["question"], data=q))
        db.commit()
