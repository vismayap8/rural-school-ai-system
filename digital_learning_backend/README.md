# Digital Learning Platform – Backend

This FastAPI backend matches the current React frontend API calls.

## 1. Requirements
- Python 3.10 or newer
- Node/React frontend already created
- Internet connection for installing Python packages

## 2. Create and activate a virtual environment

Open a terminal inside this `backend` folder.

Windows:
```bash
py -m venv .venv
.venv\Scripts\activate
```

If `py` is not recognized, try:
```bash
python -m venv .venv
.venv\Scripts\activate
```

## 3. Install packages
```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## 4. Start the backend
```bash
uvicorn main:app --reload
```

Open:
- http://127.0.0.1:8000
- http://127.0.0.1:8000/docs
- http://127.0.0.1:8000/health

Keep this terminal running.

## 5. Connect React to the backend

In the React/Vite frontend root (the folder containing `package.json`), create a file named `.env` with:

```env
VITE_API_URL=http://127.0.0.1:8000
```

Stop and restart the frontend dev server after creating/changing `.env`:
```bash
npm run dev
```

The frontend and backend need separate terminals.

## 6. Add the dataset later

Copy the completed JSONL file to:
`backend/data/final_dataset/class6_ai_ready_v2.jsonl`

Create the folders if needed. The dataset loader supports common text fields such as `text`, `content`, `chunk`, `page_content`, and `text_content`, and tries to filter using subject/language metadata. If your JSONL uses different field names, update `services/dataset_service.py` after checking one sample record.

The current code uses keyword-overlap retrieval so the backend can run without FAISS. Once your final FAISS index and embedding model details are confirmed, retrieval can be upgraded to semantic search. Do not guess the index filename or metadata schema.

## 7. Current functionality and limitations
- Teacher accounts are stored in SQLite and passwords are hashed.
- Textbook and AI endpoints return dataset-based passages when the JSONL file is present.
- Notes and answers are currently assembled from retrieved textbook passages; this is a working baseline, not a full generative AI model.
- Teaching feedback and classroom activities are basic rule/template outputs.
- The frontend currently stores My Resources in browser localStorage; persistent per-teacher resource APIs are not yet connected.
- Use only sample/test teacher credentials while developing. This starter backend is not production-hardened.

## API endpoints
- POST `/auth/register`
- POST `/auth/login`
- POST `/textbook/content`
- POST `/ai/notes`
- POST `/ai/explain`
- POST `/ai/question-paper`
- POST `/ai/teaching-feedback`
- POST `/ai/classroom-activity`
- GET `/health`
