import time
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from ..config import MAX_ANSWER_CHARS, ROLE_TOPICS
from ..database.db import get_db
from ..interview.adaptive_engine import InterviewState
from ..interview.reporting import build_report
from ..models import db_models as m
from ..models.schemas import AnswerIn, StartIn
from ..services.context import engine
from ..services.evaluation import evaluate
from ..services.speech import SpeechError, speech_service
from inference import predict_answer

router = APIRouter(prefix="/api/interview", tags=["interview"])


def _session(db: Session, sid: str) -> tuple[m.InterviewSession, InterviewState]:
    row = db.get(m.InterviewSession, sid)
    if not row:
        raise HTTPException(404, "Interview session not found.")
    return row, InterviewState.from_dict(row.state)


def _progress(row, st: InterviewState) -> dict:
    el = int(time.time() - st.started_at)
    total_s = st.config["duration_minutes"] * 60
    return {"answered": len(st.records), "total": st.config["num_questions"], "elapsed_s": el, "duration_s": total_s, "remaining_s": max(0, total_s - el), "difficulty_level": ["Easy", "Medium", "Hard"][st.level]}


def _save(row, st):
    row.state = st.to_dict()
    row.status = "completed" if st.finished else "active"


def _finalize(db: Session, row: m.InterviewSession, st: InterviewState):
    st.finished = True
    now = time.time()
    rep = build_report(st.config, st.records, row.resume.profile, st.started_at, now)
    if row.report:
        row.report.data = rep
    else:
        row.report = m.InterviewReport(data=rep)
    row.overall_score = rep["overall_score"]
    row.finished_at = datetime.now(timezone.utc)
    _save(row, st)


def _need_model():
    try:
        predict_answer.load_model()
    except predict_answer.ModelNotFoundError as e:
        raise HTTPException(503, str(e))


@router.get("/meta/options")
def options():
    return {"roles": list(ROLE_TOPICS.keys())}


@router.get("/history")
def history(db: Session = Depends(get_db)):
    rows = db.query(m.InterviewSession).order_by(m.InterviewSession.started_at.desc()).limit(50).all()
    return [{"session_id": r.id, "started_at": r.started_at.isoformat(), "status": r.status, "overall_score": r.overall_score, "role": r.config.get("target_role"),
             "category": r.config.get("category"), "answered": len(r.state.get("records", [])), "candidate": r.resume.candidate.name or "Candidate"} for r in rows]


@router.post("/start")
def start(body: StartIn, db: Session = Depends(get_db)):
    _need_model()
    res = db.get(m.Resume, body.resume_id)
    if not res:
        raise HTTPException(404, "Resume not found. Upload your resume first.")
    cfg = body.config.model_dump()
    st = engine.new_state(res.profile, cfg)
    q = engine.select_next(st)
    if not q:
        raise HTTPException(409, "No questions are available for this configuration.")
    row = m.InterviewSession(id=str(uuid.uuid4()), resume_id=res.id, config=cfg, state=st.to_dict())
    _save(row, st)
    db.add(row); db.commit()
    return {"session_id": row.id, "question": engine.public_question(q), "progress": _progress(row, st)}


@router.get("/{session_id}/question")
def get_question(session_id: str, db: Session = Depends(get_db)):
    row, st = _session(db, session_id)
    return {"finished": st.finished, "question": engine.public_question(st.current), "progress": _progress(row, st)}


@router.post("/{session_id}/answer")
def submit_answer(session_id: str, body: AnswerIn, db: Session = Depends(get_db)):
    row, st = _session(db, session_id)
    text = " ".join(body.answer.split())
    if st.finished or not st.current:
        raise HTTPException(409, "This interview is already finished. Open the report.")
    if len(text) < 2:
        raise HTTPException(400, "Please type or record an answer before submitting.")
    if len(text) > MAX_ANSWER_CHARS:
        raise HTTPException(400, f"Answer too long (max {MAX_ANSWER_CHARS} characters).")
    _need_model()
    q = st.current
    ev = evaluate(q, text)
    ans = m.CandidateAnswer(session_id=row.id, seq=len(st.records) + 1, question_key=q["key"], question_id=q["question_id"], question_text=q["question"], answer_text=text, input_mode=body.input_mode)
    ans.evaluation = m.AnswerEvaluation(predicted_label=ev["label"], probabilities=ev["probabilities"], similarity=ev["similarity"], concept_coverage=ev["concept_coverage"], score=ev["score"], details=ev)
    db.add(ans)
    engine.record_answer(st, q, text, ev)
    nxt = None if st.finished else engine.select_next(st)
    if st.finished:
        _finalize(db, row, st)
    else:
        _save(row, st)
    db.commit()
    return {"accepted": True, "finished": st.finished, "next_question": engine.public_question(nxt), "progress": _progress(row, st)}


@router.post("/{session_id}/finish")
def finish(session_id: str, db: Session = Depends(get_db)):
    row, st = _session(db, session_id)
    if not st.finished:
        _finalize(db, row, st)
        db.commit()
    return {"finished": True, "progress": _progress(row, st)}


@router.post("/{session_id}/transcribe")
async def transcribe(session_id: str, audio: UploadFile = File(...), db: Session = Depends(get_db)):
    _session(db, session_id)
    data = await audio.read()
    try:
        return speech_service.transcribe(data, audio.content_type or "", audio.filename or "")
    except SpeechError as e:
        return JSONResponse(status_code=e.status, content={"error": {"code": "speech_error", "message": str(e)}})


@router.get("/{session_id}/report")
def report(session_id: str, db: Session = Depends(get_db)):
    row, st = _session(db, session_id)
    if row.status != "completed" or not row.report:
        raise HTTPException(409, "The report is available after the interview is finished.")
    return {"session_id": row.id, "started_at": row.started_at.isoformat(), "report": row.report.data}
