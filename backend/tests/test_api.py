import io
from app.services.speech import SpeechError, speech_service


def test_health(client):
    h = client.get("/api/health").json()
    assert h["status"] == "ok" and h["model_loaded"] is True and h["questions"] >= 100


def test_upload_validation_errors(client):
    r = client.post("/api/resume/upload", files={"file": ("a.txt", b"hello", "text/plain")})
    assert r.status_code == 422 and "Unsupported" in r.json()["error"]["message"]
    assert client.post("/api/resume/upload", files={"file": ("a.pdf", b"", "application/pdf")}).status_code == 400
    assert client.get("/api/resume/999/profile").status_code == 404


def test_full_interview_flow(client, resume_bytes):
    up = client.post("/api/resume/upload", files={"file": ("resume.pdf", resume_bytes, "application/pdf")}).json()          # 1-2
    rid, prof = up["resume_id"], up["profile"]
    assert prof["experience"][0]["organization"] == "ABC Technologies"
    prof["skills"].append("Redux")                                                                                           # edit
    assert client.put(f"/api/resume/{rid}/profile", json=prof).json()["confirmed"] is True                                  # 3
    assert "Redux" in client.get(f"/api/resume/{rid}/profile").json()["profile"]["skills"]
    cfg = {"target_role": "Full Stack Developer", "category": "mixed", "difficulty": "Adaptive", "duration_minutes": 30, "num_questions": 4, "answer_mode": "text"}
    s = client.post("/api/interview/start", json={"resume_id": rid, "config": cfg}).json()                                  # 4-5
    sid, q = s["session_id"], s["question"]
    assert "ABC Technologies" in q["text"] and "expected_answer" not in q
    assert client.get(f"/api/interview/{sid}/report").status_code == 409                                                     # not before completion
    assert client.post(f"/api/interview/{sid}/answer", json={"answer": "  "}).status_code == 400
    answers = ["I worked on the frontend of an expense management application using React.", "I developed the dashboard and reusable components with hooks.",
               "I used functional components, props and hooks like useState and useEffect.", "useEffect runs side effects after render and the dependency array controls re-runs."]
    for i, a in enumerate(answers):                                                                                         # 6-9
        r = client.post(f"/api/interview/{sid}/answer", json={"answer": a, "input_mode": "text"}).json()
        assert r["accepted"] and "score" not in str(r).lower().replace("progress", "")      # no scores leaked
        assert r["finished"] == (i == len(answers) - 1)
        if not r["finished"]:
            assert client.get(f"/api/interview/{sid}/question").json()["question"]["key"] == r["next_question"]["key"]
    assert client.post(f"/api/interview/{sid}/answer", json={"answer": "late"}).status_code == 409
    rep = client.get(f"/api/interview/{sid}/report").json()["report"]                                                        # 10-11
    assert rep["answered"] == 4 and 0 <= rep["overall_score"] <= 100 and len(rep["answers"]) == 4
    a0 = rep["answers"][0]
    assert a0["predicted_relevance"] in ("Relevant", "Partially Relevant", "Irrelevant") and a0["formula_lines"] and "similarity" in a0 and a0["communication"]["word_count"] > 5
    assert rep["scoring"]["weights"] and rep["disclaimer"] and rep["components"]["concept_coverage"] >= 0
    hist = client.get("/api/interview/history").json()                                                                       # 12
    assert any(h["session_id"] == sid and h["status"] == "completed" for h in hist)


def test_finish_early_and_report(client, resume_bytes):
    rid = client.post("/api/resume/upload", files={"file": ("r.pdf", resume_bytes, "application/pdf")}).json()["resume_id"]
    sid = client.post("/api/interview/start", json={"resume_id": rid, "config": {"category": "technical", "num_questions": 5}}).json()["session_id"]
    client.post(f"/api/interview/{sid}/answer", json={"answer": "React is a JavaScript library for building user interfaces with components"})
    assert client.post(f"/api/interview/{sid}/finish").json()["finished"]
    assert client.get(f"/api/interview/{sid}/report").json()["report"]["answered"] == 1


def test_bad_config_validation(client):
    r = client.post("/api/interview/start", json={"resume_id": 1, "config": {"num_questions": 500}})
    assert r.status_code == 422 and r.json()["error"]["code"] == "validation_error"


def test_transcribe_error_handling_and_success(client, resume_bytes, monkeypatch):
    rid = client.post("/api/resume/upload", files={"file": ("r.pdf", resume_bytes, "application/pdf")}).json()["resume_id"]
    sid = client.post("/api/interview/start", json={"resume_id": rid, "config": {}}).json()["session_id"]
    url = f"/api/interview/{sid}/transcribe"
    assert client.post(url, files={"audio": ("a.webm", b"", "audio/webm")}).status_code == 400                                    # empty recording
    assert client.post(url, files={"audio": ("a.xyz", b"123", "application/pdf")}).status_code == 415                             # unsupported format
    monkeypatch.setattr(speech_service, "_load", lambda: (_ for _ in ()).throw(SpeechError("model missing", 503)))
    r = client.post(url, files={"audio": ("a.webm", b"1234", "audio/webm")})
    assert r.status_code == 503 and "error" in r.json()                                                                            # typed mode still possible
    class FakeInfo: duration, language = 3.2, "en"
    class FakeSeg: text = " I used React hooks "
    class FakeModel:
        def transcribe(self, *a, **k): return [FakeSeg()], FakeInfo()
    monkeypatch.setattr(speech_service, "_load", lambda: FakeModel())
    ok = client.post(url, files={"audio": ("a.webm", b"1234", "audio/webm")}).json()
    assert ok["text"] == "I used React hooks" and ok["language"] == "en"
    assert client.post("/api/interview/nope/transcribe", files={"audio": ("a.webm", b"1", "audio/webm")}).status_code == 404


def test_unknown_session(client):
    assert client.get("/api/interview/nope/question").status_code == 404
