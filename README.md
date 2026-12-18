# NLP-Based Adaptive Interview Coach

An academic NLP + machine-learning project. A candidate uploads a resume (PDF), confirms the extracted profile, and is interviewed **one question at a time**. Each answer is analysed with NLP and a trained classifier, and the next question is chosen from the resume, the answer, the question graph and the candidate's performance. No external generative AI is used; everything runs locally.

> **Honesty notes (read before presenting):** the training dataset is **synthetic**; the reported scores measure how well the classifier reproduces the labelling rule on synthetic answers, not real-interview accuracy. Concept matching is lexical (with alternative-term lists and lemmas), not deep semantic understanding. The report never claims to measure confidence, honesty, intelligence or employability.

---
## 1. Quick start (copy-paste)

Prerequisites: **Python 3.11+** (tested 3.12), **Node.js 18+**, Git. Open **two terminals** at the project root.

**Terminal 1 – backend**
```bash
cd backend
python -m venv .venv
# Windows (PowerShell):  .venv\Scripts\Activate.ps1      |  Windows (cmd): .venv\Scripts\activate.bat
# macOS / Linux:         source .venv/bin/activate
pip install -r requirements.txt
python -m spacy download en_core_web_sm          # NLP model (one time)
python scripts/setup_nlp.py                      # optional: NLTK corpora (one time)
python scripts/download_whisper_model.py         # optional: local speech model (~150 MB, one time, needs internet)
uvicorn app.main:app --reload --port 8000
```
**Terminal 2 – frontend**
```bash
cd frontend
npm install
npm run dev
```
Open **http://localhost:5173**. Try `backend/sample_data/sample_resume.pdf` first.

The trained model (`backend/models/answer_classifier.pkl`) is already included. Voice is optional: without the Whisper download the interview works fully in typed mode.

Check it is healthy: http://localhost:8000/api/health (shows `model_loaded: true`) and interactive API docs at http://localhost:8000/docs.

## 2. Problem statement
Interview practice tools are usually static question lists or generic chatbots. Candidates need an interviewer that reads *their* resume, listens to the answer and adapts. This project builds one with classical NLP and supervised ML.

## 3. Objectives
Resume parsing + profile confirmation; resume-aware adaptive questioning; NLP answer analysis (relevance, concept/keyword coverage, completeness, communication indicators); a properly trained, evaluated and serialised classifier; local voice-to-text; transparent scoring and a full report; history.

## 4. Features
Landing, resume upload with editable profile, interview setup (role, type, difficulty, time, count, voice/text), interview room (one question, progress, timer, difficulty dots, mic, editable transcript, read-aloud), report (radar/bar/line charts, per-answer explanation, practice recommendations), history. 113-question bank with a follow-up graph.

## 5. Technology stack
React 18, Vite, TypeScript, Tailwind CSS 3, Recharts, Lucide · FastAPI, Uvicorn, Pydantic, SQLAlchemy + SQLite · spaCy, NLTK, regex, PhraseMatcher dictionaries · scikit-learn, NumPy, Pandas, SciPy, Joblib · PyMuPDF (+ python-docx) · Faster-Whisper (local) · browser SpeechSynthesis.

## 6. Architecture
```
 Browser (React) ──/api──▶ FastAPI ──▶ app/nlp (spaCy, resume parser, answer analysis)
                              │      ├▶ app/interview (adaptive_engine, reporting)
                              │      ├▶ app/services (evaluation, speech)
                              │      └▶ SQLite (SQLAlchemy)
                              └──▶ inference/predict_answer.py ──loads──▶ models/answer_classifier.pkl
 training/ (generate_dataset → train_model → evaluate_model) ──writes──▶ datasets/, models/, reports/
 ml_common/  text normalisation + feature transformer shared by training AND inference
```
```
backend/app/{main.py, config.py, api/, models/, database/, services/, nlp/, interview/}
backend/training/{generate_dataset.py, train_model.py, evaluate_model.py}
backend/inference/predict_answer.py      backend/question_bank/{build_question_bank.py, questions.json}
backend/datasets/interview_answers.csv   backend/models/{answer_classifier.pkl, training_metadata.json}
backend/reports/                         backend/tests/                 frontend/src/{pages,components,hooks,services,context,types}
```

## 7. NLP techniques
**Resume** (`app/nlp/resume_parser.py`): PyMuPDF text → cleaning (de-hyphenation, bullets, whitespace) → section detection (heading dictionary) → spaCy (sentence/word tokenisation, lemmas, POS, NER for ORG/PERSON) → **PhraseMatcher** over a ~115-entry custom skills dictionary with aliases (generic NER does not know React or Node.js) → rule-based entry splitting for experience/projects/education → `profile` JSON.
**Answers** (`app/nlp/pipeline.py`, `answer_analysis.py`): clean → sentence + word tokenise → stop-word removal (NLTK + built-in) → lemmatise → POS → skill/focus-term extraction → TF-IDF + cosine similarity → classifier → evaluation. Concept matching accepts per-question **alternative terminology** and spaCy lemmas, so valid synonyms are not penalised.

## 8. Dataset generation (SYNTHETIC)
`python training/generate_dataset.py` → `datasets/interview_answers.csv` (**1,689 rows**, 113 questions, 18 topic groups, seed 42). Answers are composed from each question's concept statements with controlled variation: alternative terminology, filler words, imperfect grammar, short/detailed styles, unnecessary information, misconceptions, off-topic and generic non-answers, answers to *other* questions (same-topic hard negatives). **Label rule:** Relevant ≥ 70 % of expected concepts stated; Partially Relevant = some but < 70 %; Irrelevant = ≈ none (generic, wrong-topic or incorrect statements). Every row is **re-validated** against the concept matcher; near-duplicates (Jaccard ≥ 0.85 within a question) and label violations are dropped (119 dropped).
Columns: `example_id, question_id, question, topic, category, expected_answer, candidate_answer, expected_concepts, concepts_spec, detected_concepts, concept_coverage, answer_style, label`.
Class distribution: Relevant 642 · Irrelevant 541 · Partially Relevant 506.

## 9. Model training
`python training/train_model.py` (≈ 2 min on one CPU). Pipeline = `ColumnTransformer[TF-IDF on answer ‖ 6 question-aware features]` → classifier, saved **as one object** so inference reuses the fitted vocabulary. The six features: TF-IDF cosine to the reference answer, concept coverage, soft concept score, keyword coverage, answer length, question-term overlap.

**Algorithms compared:** MultinomialNB, ComplementNB, Logistic Regression, Linear SVM (calibrated for probabilities), Random Forest. **Vectoriser settings:** unigrams vs unigrams+bigrams, 5000-term vocabulary, feature-block scale 1 vs 3. 32 configurations.

## 10. Model-selection methodology (no test-set peeking)
1. Validate data (no missing values, no duplicate pairs, class balance 1.27:1).
2. Untouched **stratified, group-aware** test partition (20 %); identical answer strings never straddle train/test (verified by assertion).
3. Stage 1: all 32 configs, 5-fold StratifiedGroupKFold CV on the training partition, **macro F1** primary.
4. Stage 2: top configs + best of each family over predefined seeds `[1, 7, 21, 42, 101]` to test stability.
5. Select by mean CV macro F1 (ties: macro recall, lower std). The seed is the one whose CV score is **closest to the median** – never chosen by test score.
6. Refit on the full training partition, evaluate **once** on the test set, save.
7. Extra diagnostic (not used for selection): train without 23 questions, test on them.

Outputs in `backend/reports/`: `evaluation_report.md`, `model_comparison_stage1.csv`, `model_comparison_seed_stability.csv`, `classification_report.txt`, `confusion_matrix.png`; metadata in `models/training_metadata.json`.

## 11. Results of the shipped model (produced by the training run)
| Item | Value |
|---|---|
| Selected model | Logistic Regression (C = 10, class_weight = balanced), TF-IDF unigrams+bigrams, 5000 terms, feature scale 3 |
| Locked random seed | **21** (CV macro-F1 per seed: 0.9842, 0.9865, 0.9857, 0.9857, 0.9865) |
| Cross-validation macro F1 | **0.9857 ± 0.0008** (stable; instability flag = false) |
| Test macro F1 / accuracy | **0.9873 / 0.9882** |
| Test macro precision / recall | 0.9873 / 0.9873 |
| Unseen-question diagnostic | macro F1 0.9751, accuracy 0.9767 |
Naive Bayes scored much lower (best CV macro F1 0.658) because it handles the dense similarity features poorly. **Interpretation:** the high scores reflect a rule-generated synthetic dataset; expect lower performance on real human answers. Re-running training overwrites these files with the new real numbers.

Metrics: *Macro F1* = unweighted mean of per-class F1 (treats every class equally, robust to imbalance); *accuracy* = share correct; *macro precision/recall* = unweighted class means; *weighted F1* weights classes by support.

## 12. Load the model / run inference independently
```bash
cd backend
python inference/predict_answer.py --question-id REACT_003 --answer "useEffect runs side effects after render; the dependency array controls re-runs"
python training/evaluate_model.py          # re-scores the saved model on the saved test split
```
```python
from inference.predict_answer import predict_relevance, get_class_probabilities, evaluate_answer, get_answer_feedback
predict_relevance("What is React?", "React is a JavaScript library for building UIs with components")
```
The backend calls `load_model()` once in the FastAPI lifespan. If the pickle is missing the API returns a clear 503 telling you to run the training commands.

## 13. Adaptive questioning algorithm (`app/interview/adaptive_engine.py`)
For every unasked candidate (bank questions + resume-template questions filled with your org/project/tech/focus):
```
Score = 0.25·TopicRelevance + 0.20·ResumeRelevance + 0.25·PreviousAnswerRelevance
      + 0.20·DifficultySuitability + 0.10·UnaskedBonus
      + bonuses (graph follow-up +0.15, foundation after weak answer +0.25, clarify missed concept +0.20,
                 mentioned/implied in answer +0.15, resume opening +0.20 / new thread +0.25, HR balance +0.50)
      − penalties (topic streak −0.30, too many resume follow-ups −0.50)
```
Weights and thresholds are in `app/config.py`. *Previous-answer relevance* = overlap between lemmatised answer terms and the question's keywords; topics are also *implied* by vocabulary (components, props, hooks → React). *Difficulty:* target level = current level ±1 according to the last answer; the stored level moves only when the average of the last 2 answers since the last change is ≥ 0.65 (up) or < 0.35 (down). **Safeguards:** never repeat a key; hard-exclude a topic after 3 in a row; Hard technical questions need a prior answer ≥ 0.45 on that topic; follow-up chain depth limit 3; resume follow-ups only after the thread's intro question; question-count and time limits. Each asked question stores its breakdown ("why this question"), shown in the report.

## 14. Scoring (`app/nlp/answer_analysis.py`)
`answer score = 0.30·relevance + 0.30·concept coverage + 0.15·similarity + 0.10·completeness + 0.15·communication`. Relevance = P(Relevant) + 0.5·P(Partially Relevant) from the classifier. The report shows machine-predicted relevance, concept coverage, similarity and rule-based indicators **separately** and prints the formula per answer. Expected answers and scores are never sent to the candidate before the interview ends.

## 15. Speech-to-text
Browser `MediaRecorder` → `POST /api/interview/{id}/transcribe` → Faster-Whisper (`base.en`, CPU, int8, local) → text placed in the editable answer box. Handles empty recordings (400), oversize (413), unsupported formats (415), undecodable audio/no speech (422) and missing model/library (503 → "type your answer"). Download the model once with `python scripts/download_whisper_model.py`; afterwards it is offline. Read-aloud uses browser SpeechSynthesis.

## 16. API
| Method & path | Purpose |
|---|---|
| `GET /api/health` | model/NLP/speech status |
| `POST /api/resume/upload` | multipart PDF/DOCX → `{resume_id, profile, stats, warnings}` |
| `GET/PUT /api/resume/{id}/profile` | read / save the confirmed profile |
| `POST /api/interview/start` | `{resume_id, config}` → `{session_id, question, progress}` |
| `GET /api/interview/{sid}/question` | current question + progress |
| `POST /api/interview/{sid}/answer` | `{answer, input_mode}` → `{finished, next_question, progress}` (no scores) |
| `POST /api/interview/{sid}/transcribe` | multipart `audio` → `{text, duration_s}` |
| `POST /api/interview/{sid}/finish` | end early |
| `GET /api/interview/{sid}/report` | report (409 until finished) |
| `GET /api/interview/history` | past sessions |
Errors are always `{"error": {"code", "message"}}`; internal exceptions are logged, never leaked.

## 17. Database
SQLite via SQLAlchemy; tables created idempotently at start-up (`database/db.py::init_db`): `candidates, resumes, extracted_skills, experiences, projects, questions, interview_sessions, candidate_answers, answer_evaluations, interview_reports`. The DB file is `backend/interview_coach.db`.

## 18. Tests
```bash
cd backend && python -m pytest -q        # 28 tests
```
Covers resume extraction, skills/NER, preprocessing, TF-IDF feature, model load/inference/missing-model error, question selection, adaptive difficulty, state limits, speech error handling (mocked Whisper), all API endpoints, report generation and the complete 12-step flow (upload → profile → confirm → start → answer ×N → report → history). Frontend: `npm run typecheck` and `npm run build`.

## 19. Regenerate everything
```bash
cd backend
python question_bank/build_question_bank.py   # questions.json (validates every statement matches its concept)
python training/generate_dataset.py           # CSV
python training/train_model.py                # model + reports
python scripts/make_sample_resume.py          # demo PDF
```

## 20. Troubleshooting
| Symptom | Fix |
|---|---|
| "Cannot reach the server" in UI | Start the backend (`uvicorn app.main:app --reload --port 8000`) |
| 503 "Trained model not found" | `python training/generate_dataset.py && python training/train_model.py` |
| Pickle / scikit-learn version warning | Retrain with your version: `python training/train_model.py` |
| `Can't find model 'en_core_web_sm'` | `python -m spacy download en_core_web_sm` (app falls back to rules, but install it) |
| "No selectable text found" | The PDF is a scan/image; export a text PDF (no OCR is included) |
| Mic button disabled / blocked | Allow the microphone in the browser; use Chrome/Edge/Firefox on `localhost` |
| "speech model is not available" | `python scripts/download_whisper_model.py` once online, or type answers |
| Port in use | `uvicorn ... --port 8001` and set `VITE_BACKEND_URL=http://127.0.0.1:8001` before `npm run dev` |
| PowerShell blocks venv activation | `Set-ExecutionPolicy -Scope Process Bypass` |

## 21. Limitations
Synthetic training data (see honesty notes); lexical concept matching can miss correct answers phrased very differently; no OCR for scanned resumes; resume section parsing is rule-based and works best on standard single-column resumes (hence the confirmation screen); Whisper transcription accuracy depends on microphone and accent; English only; single local user (no authentication); the speech model could not be downloaded or exercised in the build sandbox, so transcription is tested with a mocked model only.

## 22. Future enhancements
Collect real consented answers and retrain; sentence-embedding similarity (e.g. a local MiniLM) for deeper semantics; OCR for scans; multi-user login; more question topics; answer-quality calibration with human raters; export report as PDF.

Team workflow, role split and GitHub instructions: see **docs/TEAM_AND_GITHUB_GUIDE.md**.
