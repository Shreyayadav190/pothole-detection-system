# RoadWatch AI: pothole detection, severity and repair-planning system

React + Vite + Tailwind frontend, FastAPI + SQLAlchemy (SQLite) backend, Ultralytics YOLO detector,
Hugging Face / VADER complaint analysis, rule-based severity, priority and repair guidance.

> **Honest status.** The code is complete and the automated tests pass, but **no pothole model is included.**
> You must download a dataset and train (Steps 5-7). Until `backend/models/best.pt` exists, `/api/detect` returns
> a clear "model unavailable" error and reports are saved without image analysis. Nothing is faked.

## Architecture
```
Browser (React) --axios--> FastAPI --> SQLite (SQLAlchemy)
                              |--> YOLO detector (backend/models/best.pt)
                              |--> severity rules -> recommendation rules
                              '--> complaint NLP (transformers/VADER) + risk rules -> priority score
```
Folders: `frontend/` UI, `backend/app/` API + ML modules, `backend/training/` dataset prep, train, evaluate,
`backend/tests/` pytest suite, `backend/models/` trained weights (git-ignored).

Hardware: the app runs on any laptop (CPU inference takes ~0.2-1 s per image with yolov8n). Training is far faster
on an NVIDIA GPU (4+ GB VRAM); otherwise use free Google Colab with a T4 GPU (Step 6).

## Step-by-step on Windows + VS Code
**1. Install tools** - Python 3.10-3.12 (python.org; tick "Add python.exe to PATH"), Node.js LTS (nodejs.org), VS Code, Git.
Check in a terminal: `python --version`, `node --version`, `npm --version`.

**2. Open the project** - VS Code > File > Open Folder > `pothole-detection-system`. Open a terminal with Ctrl+`.

**3. Backend setup** (folder: `pothole-detection-system\backend`)
```
cd backend
python -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
copy .env.example .env
```
If PowerShell blocks activation: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`, then retry.
Edit `.env`: set a long random `SECRET_KEY`, and change `ADMIN_EMAIL` / `ADMIN_PASSWORD`.
Tip for a smaller install: install the CPU build of PyTorch first (`pip install torch --index-url https://download.pytorch.org/whl/cpu`),
then `pip install -r requirements.txt`.
In VS Code press Ctrl+Shift+P > "Python: Select Interpreter" > choose `backend\.venv`.

**4. Initialise the database** - automatic. Tables and the first admin (from `.env`) are created when the server starts.

**5. Prepare a dataset** (folder: `backend`). For RDD2022, read `DATASET.md`, download the India subset from figshare,
and unzip to `backend\datasets\raw\RDD2022\India`. Then:
```
python training/prepare_dataset.py --source rdd2022 --input datasets/raw/RDD2022/India/train --preview 12
```
For a Pascal VOC pothole dataset, place its `annotated-images` folder (images and same-named XML annotations) at
`backend\datasets\raw\annotated-potholes-dataset\annotated-images`, then run:
```
python training/prepare_dataset.py --source voc --input datasets/raw/annotated-potholes-dataset/annotated-images --preview 12
```
Check `datasets/pothole/dataset_report.json` and the images in `datasets/pothole/preview/` (boxes should sit on potholes).
VOC annotations use the case-insensitive class name `pothole` by default; override it with `--class-name` if needed.
For a ready YOLO dataset use `--source yolo --input <folder>` instead.

**6. Train** (folder: `backend`)
```
python training/train.py --epochs 50 --batch 16 --device 0      # NVIDIA GPU
python training/train.py --epochs 30 --batch 8 --device cpu     # CPU, slow
python training/train.py --resume                                # resume after interruption
```
`train.py` fine-tunes COCO-pretrained `yolov8n.pt` (downloaded automatically) and copies the best checkpoint to
`backend/models/best.pt`. Curves are in `training/runs/pothole/results.png`.
*Google Colab:* upload the `backend` folder (or the prepared `datasets/pothole`) to Drive, choose Runtime > T4 GPU, then
`!pip install ultralytics`, `%cd backend`, run the same `train.py` command with `--device 0`, and download `best.pt`.

**7. Evaluate on the held-out test split** (folder: `backend`)
```
python training/evaluate.py
```
Prints and saves precision, recall, F1, mAP@0.5 and mAP@0.5:0.95 plus the confusion matrix and PR curves in
`training/runs/eval_test/`. Report the values you actually measure. Meaning: precision = share of predicted boxes that are
real potholes; recall = share of real potholes found; mAP@0.5 = average precision at IoU 0.5; mAP@0.5:0.95 = stricter average over IoU 0.5-0.95.

**8. Run the backend** (folder: `backend`, venv active)
```
uvicorn app.main:app --reload --port 8000
```
Open http://localhost:8000/docs (Swagger). `GET /api/health` shows `model_loaded`. The first run with the transformer
sentiment model downloads ~500 MB; set `SENTIMENT_BACKEND=vader` in `.env` to skip it.

**9. Run the frontend** (new terminal, folder: `frontend`)
```
cd frontend
copy .env.example .env
npm install
npm run dev
```
Open http://localhost:5173. Log in as the admin from your `.env` to use the Admin page.

**10. Test via Swagger** - in `/docs` click Authorize, enter admin email as username + password, then try
`POST /api/detect`, `POST /api/reports`, `PATCH /api/reports/{id}/status`, `GET /api/dashboard/stats`.

**11. Automated tests** (folder: `backend`): `pytest -q`. They use a temporary database, no trained weights and
the VADER sentiment backend. A clearly marked test double stands in for the detector only inside tests.
Frontend-to-backend integration: follow `MANUAL_TEST_CHECKLIST.md`.

## Troubleshooting
- `ModuleNotFoundError: app` - run uvicorn/pytest from the `backend` folder.
- Browser shows "Cannot reach the server" - backend not running, or `FRONTEND_ORIGIN` in `backend/.env` differs from the URL in the address bar (CORS).
- `model_unavailable` (503) - train first, or copy a trained `best.pt` to `backend/models/`.
- `torch` install is huge/slow - use the CPU wheel command above. CUDA errors - check `python -c "import torch;print(torch.cuda.is_available())"`; use `--device cpu` if False.
- Windows training freezes or "paging file too small" - lower `--workers` to 0 and `--batch` to 4-8.
- Port in use - `uvicorn ... --port 8001` and set `VITE_API_URL` and CORS origin accordingly.
- Admin password changed in `.env` has no effect - the admin is only created once; delete `backend/pothole.db` (loses data) or change it via the DB.

## Design notes and limits
- Severity is an **estimated visual severity** from box size relative to the image, count, and reported conditions (`SEVERITY_CONFIG` in `app/core/config.py`). It does not measure depth or real size.
- Sentiment (tone) never decides danger. Urgency comes from explicit risk cues (`RISK_RULES`); positive tone never lowers priority. Keyword rules ignore negation ("no accident") and English only. To add Hindi, implement another `SentimentBackend` in `app/ml/sentiment.py` and extend the rules.
- Repair text is guidance only and always defers to the responsible road engineer.
- Citizen contact details are visible to admins only. Uploads are re-encoded and renamed; client paths are never used.
- Deployment beyond localhost: set a strong `SECRET_KEY`, use HTTPS, switch `DATABASE_URL` to PostgreSQL, and add rate limiting.
