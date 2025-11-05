import numpy as np
import os
from typing import Dict

MODEL_PATH = os.path.join(os.path.dirname(__file__), "mood_model.h5")

def predict_mood(features: Dict) -> str:
    """
    Placeholder mood predictor.
    - If you have a trained TensorFlow model, load and predict here.
    - Otherwise, a simple heuristic maps tempo and chroma to moods.
    """
    tempo = features.get("tempo", 120)
    chroma_mean = features.get("chroma_mean", [0]*12)
    pitch_energy = sum(chroma_mean[:4])  # energy in lower pitches (rough heuristic)

    if tempo > 120 and pitch_energy > 0.2:
        return "energetic"
    if tempo < 70 and pitch_energy < 0.15:
        return "calm"
    if tempo < 90:
        return "sad"
    return "neutral"