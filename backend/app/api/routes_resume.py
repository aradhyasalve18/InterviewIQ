from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

from ..config import MAX_RESUME_MB
from ..database.db import get_db
from ..models import db_models as m
from ..models.schemas import ProfileIn
from ..nlp.resume_parser import ResumeError, parse_resume
from ..nlp.skills import SKILLS

router = APIRouter(prefix="/api/resume", tags=["resume"])


def save_profile_rows(db: Session, resume: m.Resume, profile: dict):
    resume.skills.clear(); resume.experiences.clear(); resume.projects.clear()
    for s in profile.get("skills", []):
        resume.skills.append(m.ExtractedSkill(name=s, category=SKILLS.get(s, ("", []))[0]))
    for e in profile.get("experience", []):
        resume.experiences.append(m.Experience(**{k: e.get(k) for k in ("organization", "role", "duration", "description", "is_internship", "technologies") if k in e}))
    for p in profile.get("projects", []):
        resume.projects.append(m.Project(name=p["name"], description=p.get("description", ""), technologies=p.get("technologies", [])))
    resume.profile = profile


@router.post("/upload")
async def upload_resume(file: UploadFile = File(...), db: Session = Depends(get_db)):
    data = await file.read()
    if not data:
        raise HTTPException(400, "The uploaded file is empty.")
    if len(data) > MAX_RESUME_MB * 1024 * 1024:
        raise HTTPException(413, f"File too large (max {MAX_RESUME_MB} MB).")
    try:
        parsed = parse_resume(data, file.filename or "resume.pdf")
    except ResumeError as e:
        raise HTTPException(422, str(e))
    p = parsed["profile"]
    cand = m.Candidate(name=p["name"], email=p["email"])
    db.add(cand); db.flush()
    res = m.Resume(candidate_id=cand.id, filename=file.filename or "resume", raw_text=parsed["text"], profile=p, stats=parsed["stats"])
    db.add(res); db.flush()
    save_profile_rows(db, res, p)
    db.commit()
    return {"resume_id": res.id, "filename": res.filename, "profile": res.profile, "stats": parsed["stats"], "warnings": parsed["warnings"]}


def _get(db: Session, rid: int) -> m.Resume:
    r = db.get(m.Resume, rid)
    if not r:
        raise HTTPException(404, "Resume not found. Upload it again.")
    return r


@router.get("/{resume_id}/profile")
def get_profile(resume_id: int, db: Session = Depends(get_db)):
    r = _get(db, resume_id)
    return {"resume_id": r.id, "profile": r.profile, "confirmed": r.confirmed, "stats": r.stats}


@router.put("/{resume_id}/profile")
def put_profile(resume_id: int, profile: ProfileIn, db: Session = Depends(get_db)):
    r = _get(db, resume_id)
    data = profile.model_dump()
    data["skills"] = list(dict.fromkeys(s.strip() for s in data["skills"] if s.strip()))
    save_profile_rows(db, r, data)
    r.confirmed = True
    r.candidate.name = data["name"] or r.candidate.name
    db.commit()
    return {"resume_id": r.id, "profile": r.profile, "confirmed": True}
