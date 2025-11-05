import librosa
import numpy as np
import os
import soundfile as sf

def extract_and_store_features(filepath: str, out_dir: str) -> dict:
    """
    Extract tempo, beat frames, spectrogram, MFCCs, chroma features, and save to out_dir.
    Returns a dict of features (small summary) for quick downstream use.
    """
    y, sr = librosa.load(filepath, sr=None, mono=True)
    # Tempo and beats
    tempo, beats = librosa.beat.beat_track(y=y, sr=sr)
    # Spectrogram (log)
    S = np.abs(librosa.stft(y, n_fft=2048, hop_length=512))
    log_S = librosa.amplitude_to_db(S, ref=np.max)
    # MFCCs
    mfcc = librosa.feature.mfcc(y=y, sr=sr, n_mfcc=40)
    # Chroma
    chroma = librosa.feature.chroma_stft(y=y, sr=sr)
    # Save summary arrays
    np.save(os.path.join(out_dir, "tempo.npy"), np.array([tempo]))
    np.save(os.path.join(out_dir, "beats.npy"), beats)
    np.save(os.path.join(out_dir, "spectrogram.npy"), log_S)
    np.save(os.path.join(out_dir, "mfcc.npy"), mfcc)
    np.save(os.path.join(out_dir, "chroma.npy"), chroma)
    # Save a short waveform preview (first 30s)
    max_preview_sec = 30
    preview_samples = min(len(y), int(sr * max_preview_sec))
    sf.write(os.path.join(out_dir, "preview.wav"), y[:preview_samples], sr)
    features = {
        "tempo": float(tempo),
        "mfcc_mean": np.mean(mfcc, axis=1).tolist(),
        "chroma_mean": np.mean(chroma, axis=1).tolist()
    }
    return features