from fastapi import FastAPI, UploadFile, File, BackgroundTasks, HTTPException
import aiofiles
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from uuid import uuid4
import os
from .config import STORAGE_PATH
from .audio_processing import extract_and_store_features
from .spleeter_wrapper import run_spleeter
from .models.mood_model import predict_mood
from .remix_engine import generate_remix, get_remix_status, get_remix_result
import shutil
from fastapi import Response, Body

app = FastAPI(title="PatchNotes Remix Engine")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

os.makedirs(STORAGE_PATH, exist_ok=True)

@app.post("/upload")
async def upload_track(file: UploadFile = File(...), background_tasks: BackgroundTasks = None):
    if file.content_type not in ("audio/mpeg", "audio/wav", "audio/x-wav", "audio/flac"):
        raise HTTPException(400, "Unsupported file type")
    uid = str(uuid4())
    track_dir = os.path.join(STORAGE_PATH, uid)
    os.makedirs(track_dir, exist_ok=True)
    filename = os.path.join(track_dir, file.filename)
    async with aiofiles.open(filename, "wb") as out_file:
        content = await file.read()
        await out_file.write(content)
    # Extract features immediately
    features = extract_and_store_features(filename, track_dir)
    # Run spleeter in background
    if background_tasks is not None:
        background_tasks.add_task(run_spleeter, filename, track_dir)
    else:
        run_spleeter(filename, track_dir)
    # Predict mood (best-effort)
    mood = predict_mood(features)
    return {"track_id": uid, "filename": file.filename, "mood": mood, "status": "processing"}

@app.post("/remix/{track_id}")
async def remix(track_id: str, payload: dict = Body(...)):
    """Start a remix task for a track. Expects JSON body: { "target_mood": "chill" }"""
    track_dir = os.path.join(STORAGE_PATH, track_id)
    if not os.path.isdir(track_dir):
        raise HTTPException(404, "Track not found")
    target_mood = None
    if isinstance(payload, dict):
        target_mood = payload.get("target_mood")
    if not target_mood:
        raise HTTPException(400, "Missing target_mood in request body")
    task_id = generate_remix(track_dir, target_mood)
    return {"task_id": task_id}

@app.get("/remix/status/{task_id}")
def remix_status(task_id: str):
    status = get_remix_status(task_id)
    if status is None:
        raise HTTPException(404, "Task not found")
    return {"task_id": task_id, "status": status}

@app.get("/remix/result/{task_id}")
def remix_result(task_id: str):
    path = get_remix_result(task_id)
    if not path:
        raise HTTPException(404, "Result not ready")
    return FileResponse(path, media_type="audio/mpeg", filename=os.path.basename(path))


@app.get("/storage/{track_id}/{filename}")
def get_stored_file(track_id: str, filename: str):
    """Serve any stored file for a given track. Useful for preview.wav and stems."""
    track_dir = os.path.join(STORAGE_PATH, track_id)
    if not os.path.isdir(track_dir):
        raise HTTPException(404, "Track not found")
    path = os.path.join(track_dir, filename)
    if not os.path.exists(path):
        # also check in stems subdir
        stems_path = os.path.join(track_dir, "stems", filename)
        if os.path.exists(stems_path):
            path = stems_path
        else:
            raise HTTPException(404, "File not found")
    # Try to set a reasonable media_type for audio
    ext = os.path.splitext(path)[1].lower()
    media_type = "application/octet-stream"
    if ext == ".wav":
        media_type = "audio/wav"
    elif ext == ".mp3":
        media_type = "audio/mpeg"
    return FileResponse(path, media_type=media_type, filename=os.path.basename(path))


@app.get("/track/{track_id}/stems")
def list_stems(track_id: str):
    track_dir = os.path.join(STORAGE_PATH, track_id)
    stems_dir = os.path.join(track_dir, "stems")
    if not os.path.isdir(track_dir):
        raise HTTPException(404, "Track not found")
    if not os.path.isdir(stems_dir):
        return JSONResponse({"stems": []})
    files = [f for f in os.listdir(stems_dir) if f.lower().endswith(".wav") or f.lower().endswith(".mp3")]
    return JSONResponse({"stems": files})