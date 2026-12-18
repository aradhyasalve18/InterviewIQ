# Team, roles and GitHub guide

## A. Suggested split for 4 members (adjust for 3 or 5)
| Person | Owns | Key files | Can demo/explain |
|---|---|---|---|
| **1 – Frontend & UX** | All screens, charts, mic recording, read-aloud | `frontend/src/**` | UI flow, API calls (`services/api.ts`), recorder hook, report charts |
| **2 – Backend & Database** | FastAPI routes, DB schema, validation, speech service, error handling | `backend/app/api/`, `database/`, `models/`, `services/speech.py`, `main.py` | Endpoints, tables, error format, Faster-Whisper integration |
| **3 – NLP & Adaptive Engine** | Resume parser, skills dictionary, NLP pipeline, adaptive engine, scoring/report | `app/nlp/`, `app/interview/`, `app/config.py` | spaCy/PhraseMatcher, selection formula, thresholds, scoring formula |
| **4 – ML, Data & QA/Docs** | Question bank, dataset generation, training, inference, tests, README | `question_bank/`, `training/`, `inference/`, `ml_common/`, `tests/`, `reports/`, `README.md` | Dataset design, model comparison, macro F1, seed policy, confusion matrix |
With 3 people merge 2 into 1 or 3. Everyone should read sections 7–15 of the README before the viva.

## B. Create the GitHub repository (one person, click by click)
1. Go to https://github.com and sign in → click the **+** (top right) → **New repository**.
2. Repository name: `adaptive-interview-coach`. Choose **Private** (or Public) . **Do not** tick "Add a README", ".gitignore" or a license (the project already has them). Click **Create repository**.
3. Unzip the project. Open a terminal inside the `adaptive-interview-coach` folder and run (replace `YOUR-USER`):
```bash
git init
git add .
git status          # make sure node_modules, .venv and *.db are NOT listed
git commit -m "Initial commit: NLP-Based Adaptive Interview Coach"
git branch -M main
git remote add origin https://github.com/YOUR-USER/adaptive-interview-coach.git
git push -u origin main
```
If asked to log in, use your GitHub username and a **Personal Access Token** (GitHub → Settings → Developer settings → Personal access tokens → Tokens (classic) → Generate new token → tick `repo`) as the password.
4. Add teammates: repository page → **Settings** → **Collaborators** → **Add people** → enter their GitHub usernames → they accept the email invite.

## C. Every teammate: get the code and run it
```bash
git clone https://github.com/YOUR-USER/adaptive-interview-coach.git
cd adaptive-interview-coach
```
Then follow README section 1 (two terminals). The trained `.pkl` and dataset are in the repo, so no retraining is needed.

## D. Daily workflow (avoids merge conflicts)
```bash
git checkout main && git pull                    # start from the latest code
git checkout -b feature/short-name               # e.g. feature/report-charts
# ...edit only the files you own...
git add <files>
git commit -m "Describe the change"
git push -u origin feature/short-name
```
On GitHub click **Compare & pull request** → ask one teammate to review → **Merge pull request**. Then `git checkout main && git pull`.
Rules: never commit `.env`, `node_modules`, `.venv`, `*.db`. If you change the question bank, tokenizer/stemmer (`ml_common/`) or features, **retrain** (`python training/generate_dataset.py && python training/train_model.py`) and commit the new `models/` and `datasets/` together, otherwise training and inference disagree. Run `python -m pytest -q` (backend) and `npm run build` (frontend) before every push.

## E. Viva / demo script (5 minutes)
1. `GET /api/health` → classifier loaded. 2. Upload `sample_resume.pdf`, show extracted profile, edit one skill. 3. Start a 5-question mixed interview; answer well, then badly, and show the next question/difficulty change. 4. Use the mic (if the Whisper model is downloaded). 5. Open the report: explain the five components, the formula and the confusion matrix in `backend/reports/`. 6. State the limitations: synthetic data, lexical matching.
