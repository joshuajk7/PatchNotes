import os
import uuid
import numpy as np
import soundfile as sf
import librosa
from pydub import AudioSegment, effects
from threading import Thread
from typing import Optional

TASKS = {}  # task_id -> {status, out_path}

def _load_stem_if_exists(stems_dir, name):
    path = os.path.join(stems_dir, f"{name}.wav")
    if os.path.exists(path):
        y, sr = librosa.load(path, sr=None, mono=True)
        return y, sr
    return None, None

def _apply_time_and_pitch(y, sr, time_stretch=1.0, pitch_shift_steps=0):
    # time stretch (librosa)
    if time_stretch != 1.0:
        y = librosa.effects.time_stretch(y, rate=time_stretch)
    if pitch_shift_steps != 0:
        y = librosa.effects.pitch_shift(y, sr=sr, n_steps=pitch_shift_steps)
    return y

def _save_numpy_to_wav(y, sr, path):
    sf.write(path, y, sr)

def _mix_stems_to_mp3(stems_wav_paths, out_path):
    # Load with pydub and overlay stems
    if not stems_wav_paths:
        return None
    base = AudioSegment.from_file(stems_wav_paths[0], format="wav")
    for p in stems_wav_paths[1:]:
        piece = AudioSegment.from_file(p, format="wav")
        base = base.overlay(piece)
    # normalize & export MP3
    base = effects.normalize(base)
    base.export(out_path, format="mp3", bitrate="192k")
    return out_path

def _remix_worker(track_dir, target_mood, task_id):
    TASKS[task_id] = {"status": "running", "out_path": None}
    try:
        stems_dir = os.path.join(track_dir, "stems")
        # Load stems if available
        vocals, sr = _load_stem_if_exists(stems_dir, "vocals")
        drums, _ = _load_stem_if_exists(stems_dir, "drums")
        bass, _ = _load_stem_if_exists(stems_dir, "bass")
        other, _ = _load_stem_if_exists(stems_dir, "other")
        stems = []
        # Choose transformation params based on mood mapping
        if target_mood == "chill":
            time_stretch = 0.9
            pitch_shift = -2
            reverb = 0.3
        elif target_mood == "energetic":
            time_stretch = 1.15
            pitch_shift = 2
            reverb = 0.1
        elif target_mood == "lofi":
            time_stretch = 0.95
            pitch_shift = -1
            reverb = 0.25
        elif target_mood == "cinematic":
            time_stretch = 1.05
            pitch_shift = 0
            reverb = 0.5
        else:
            time_stretch = 1.0
            pitch_shift = 0
            reverb = 0.2
        tmp_wavs = []
        for name, arr in (("vocals", vocals), ("drums", drums), ("bass", bass), ("other", other)):
            if arr is None:
                continue
            transformed = _apply_time_and_pitch(arr, sr, time_stretch, pitch_shift)
            tmp_path = os.path.join(track_dir, f"{task_id}_{name}.wav")
            _save_numpy_to_wav(transformed, sr, tmp_path)
            tmp_wavs.append(tmp_path)
        # Mix stems
        out_path = os.path.join(track_dir, f"{task_id}_remix.mp3")
        mixed = _mix_stems_to_mp3(tmp_wavs, out_path)
        # Cleanup temp wavs
        for p in tmp_wavs:
            try:
                os.remove(p)
            except:
                pass
        TASKS[task_id]["status"] = "done"
        TASKS[task_id]["out_path"] = mixed
    except Exception as e:
        TASKS[task_id]["status"] = f"error: {e}"
        TASKS[task_id]["out_path"] = None

def generate_remix(track_dir: str, target_mood: str) -> str:
    task_id = str(uuid.uuid4())
    # Run worker in background thread (replace with Celery for production)
    Thread(target=_remix_worker, args=(track_dir, target_mood, task_id), daemon=True).start()
    TASKS[task_id] = {"status": "queued", "out_path": None}
    return task_id

def get_remix_status(task_id: str) -> Optional[str]:
    t = TASKS.get(task_id)
    if not t:
        return None
    return t["status"]

def get_remix_result(task_id: str) -> Optional[str]:
    t = TASKS.get(task_id)
    if not t:
        return None
    if t["status"] == "done":
        return t["out_path"]
    return None