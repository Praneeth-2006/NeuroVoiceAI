"""
NeuroVoice Feature Extractor v2
================================
Extracts 16 clinical acoustic biomarkers + display features.
"""

import os, tempfile
import numpy as np
import librosa
import soundfile as sf
import parselmouth
from parselmouth.praat import call

MODEL_FEATURE_NAMES = [
    "MDVP_Fo", "MDVP_Fhi", "MDVP_Flo",
    "Jitter_pct", "Jitter_abs", "RAP", "PPQ", "DDP",
    "Shimmer_pct", "Shimmer_dB", "APQ3", "APQ5", "APQ", "DDA",
    "NHR", "HNR",
]

def _sf(val, default=0.0):
    v = float(val)
    return default if (np.isnan(v) or np.isinf(v)) else v

def extract_model_features(audio_path: str) -> list:
    y, sr = librosa.load(audio_path, sr=None)
    y_trimmed, _ = librosa.effects.trim(y, top_db=20)
    fd, tmp = tempfile.mkstemp(suffix=".wav")
    os.close(fd)
    try:
        sf.write(tmp, y_trimmed, sr)
        sound = parselmouth.Sound(tmp)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)

    pitch = sound.to_pitch()
    pv = pitch.selected_array["frequency"]
    pv = pv[pv > 0]
    if len(pv) == 0:
        raise ValueError("No voiced segments detected.")

    pp = call(sound, "To PointProcess (periodic, cc)", 75, 500)
    rap = _sf(call(pp, "Get jitter (rap)", 0, 0, 0.0001, 0.02, 1.3))
    apq3 = _sf(call([sound, pp], "Get shimmer (apq3)", 0, 0, 0.0001, 0.02, 1.3, 1.6))
    harm = call(sound, "To Harmonicity (cc)", 0.01, 75, 0.1, 1.0)
    hnr = _sf(call(harm, "Get mean", 0, 0))

    return [
        _sf(np.mean(pv)), _sf(np.max(pv)), _sf(np.min(pv)),
        _sf(call(pp, "Get jitter (local)", 0, 0, 0.0001, 0.02, 1.3)),
        _sf(call(pp, "Get jitter (local, absolute)", 0, 0, 0.0001, 0.02, 1.3)),
        rap,
        _sf(call(pp, "Get jitter (ppq5)", 0, 0, 0.0001, 0.02, 1.3)),
        _sf(rap * 3),
        _sf(call([sound, pp], "Get shimmer (local)", 0, 0, 0.0001, 0.02, 1.3, 1.6)),
        _sf(call([sound, pp], "Get shimmer (local_dB)", 0, 0, 0.0001, 0.02, 1.3, 1.6)),
        apq3,
        _sf(call([sound, pp], "Get shimmer (apq5)", 0, 0, 0.0001, 0.02, 1.3, 1.6)),
        _sf(call([sound, pp], "Get shimmer (apq11)", 0, 0, 0.0001, 0.02, 1.3, 1.6)),
        _sf(apq3 * 3),
        _sf(1.0 / hnr) if hnr > 0 else 0.0,
        hnr,
    ]

def extract_display_features(audio_path: str) -> dict:
    y, sr = librosa.load(audio_path, sr=22050)
    y_t, _ = librosa.effects.trim(y, top_db=20)
    mfcc = librosa.feature.mfcc(y=y_t, sr=sr, n_mfcc=13)
    chroma = librosa.feature.chroma_stft(y=y_t, sr=sr)
    contrast = librosa.feature.spectral_contrast(y=y_t, sr=sr)
    zcr = librosa.feature.zero_crossing_rate(y_t)
    centroid = librosa.feature.spectral_centroid(y=y_t, sr=sr)
    return {
        "mfcc_means": np.mean(mfcc, axis=1).tolist(),
        "chroma_mean": round(float(np.mean(chroma)), 6),
        "spectral_contrast_mean": round(float(np.mean(contrast)), 6),
        "zero_crossing_rate": round(float(np.mean(zcr)), 6),
        "spectral_centroid": round(float(np.mean(centroid)), 2),
    }

def extract_all_features(audio_path: str) -> dict:
    mf = extract_model_features(audio_path)
    df = extract_display_features(audio_path)
    md = {n: round(v, 6) for n, v in zip(MODEL_FEATURE_NAMES, mf)}
    return {"model_features": mf, "model_features_dict": md, "display_features": df}
