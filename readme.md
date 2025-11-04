# PatchNotes — Procedural Music Remix Engine

Overview
--------
PatchNotes is a full-stack prototype that turns a song upload into AI-guided procedural remixes. It builds on the Top_n repo's audio feature work (MFCCs, spectrograms) and adds:
- Stem separation (Spleeter)
- Feature extraction (librosa)
- A mood classifier (stub / TF model wrapper)
- A procedural remix engine (time-stretch, pitch-shift, EQ, reverb)
- A FastAPI backend with async processing
- A React frontend for upload, mood selection, preview & download

This repo is a scaffold and working prototype — not a production-ready service. It is structured to be expanded and hardened (add authentication, persistent DB, background workers, cloud storage, etc).

Quick demo (local)
------------------
1. Prereqs
   - Python 3.9+
   - Node 16+
   - ffmpeg installed and in PATH (required by pydub and Spleeter)
   - (Optional) For better stem separation install Spleeter via pip or use the Docker image

2. Backend
   - cd backend
   - pip install -r requirements.txt
   - uvicorn app.main:app --reload --port 8000

3. Frontend
   - cd frontend
   - npm install
   - npm start

4. Open http://localhost:3000

What’s included
---------------
- backend/: FastAPI + audio pipelines (feature extraction, stem separation, mood classifier stub, remix engine)
- frontend/: React app (upload, mood selection, preview player, spectrogram visual)
- docker-compose.yml: development convenience (optional)
- README with architecture and next steps

Architecture summary
--------------------
1. Client uploads audio via multipart/form-data to /upload.
2. Backend saves the original file and immediately extracts features (librosa).
3. A background task runs stem separation (Spleeter) and creates stem WAV files.
4. A mood classifier predicts the base mood; user selects a target mood.
5. When the user requests a remix, backend computes transformation parameters and creates a remixed WAV/MP3 (time-stretch, pitch-shift, EQ, reverb).
6. Client polls for remix status and streams/plays the result when ready.

Notes & extensions
------------------
- Currently the mood classifier is a pluggable wrapper. You can drop in a TensorFlow/Keras model in backend/app/models/mood_model.py.
- For scale, replace FastAPI BackgroundTasks with Celery or RQ + Redis, and use cloud storage (GCS/S3) + a persistent DB (Postgres / Firestore).
- Spleeter is invoked via a subprocess. You can swap to Demucs if desired.

License & credits
-----------------
This project uses open-source tools: Librosa, Spleeter, Pydub, TensorFlow, FastAPI, React.
