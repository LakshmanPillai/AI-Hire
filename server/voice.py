"""Voice is processed in memory. Serialize model initialization on small CPUs."""

import os
import logging
from . import research
from pathlib import Path
from threading import Lock
import numpy as np
import av
from fastapi import HTTPException
from functools import lru_cache

worker = Lock()


@lru_cache(maxsize=1)
def model():
    from faster_whisper import WhisperModel

    return WhisperModel(
        os.getenv("WHISPER_MODEL", "base"),
        device="cpu",
        compute_type="int8",
        cpu_threads=2,
    )


def transcribe(stream, preview=False):
    with worker:
        try:
            frames = []
            size = 0
            with av.open(
                stream,
                mode="r",
                options={"protocol_whitelist": "file,pipe"},
                format="matroska,webm",
            ) as video:
                converter = av.AudioResampler(format="s16", layout="mono", rate=16000)
                for frame in video.decode(audio=0):
                    for part in converter.resample(frame):
                        size += part.samples
                        if size > 16000 * 105:
                            raise ValueError()
                        frames.append(part.to_ndarray().flatten())
            samples = np.concatenate(frames).astype(np.float32) / 32768
        except Exception:
            raise HTTPException(
                422, "Audio could not be read. Please retry with Chrome or Edge."
            )
        try:
            segments, _ = model().transcribe(
                samples, beam_size=1 if preview else 5, vad_filter=True
            )
            text = " ".join(s.text.strip() for s in segments).strip()
        except Exception:
            raise HTTPException(
                503,
                "Speech model unavailable. Check the server model download or enter your answer.",
            )
        if not text:
            raise HTTPException(
                422, "No speech detected. Please repeat or enter your answer."
            )
        response = {"transcript": text[:3000]}
        if not preview:
            try:
                response["timing"] = speech_timing(samples)
            except Exception:
                logging.exception("Audio timing unavailable")
        return response


def speech_timing(samples):
    from faster_whisper.vad import get_speech_timestamps, VadOptions

    chunks = get_speech_timestamps(
        samples, VadOptions(min_silence_duration_ms=250, speech_pad_ms=30)
    )
    speech = sum(c["end"] - c["start"] for c in chunks)
    return {"recordedMs": round(len(samples) / 16), "speechMs": round(speech / 16)}


MODEL_DIR = Path(__file__).resolve().parents[1] / "ml" / "models"
TARGETS = ("engagement", "boredom", "confusion", "frustration")
FEATURES = (
    "blinkCount",
    "eyeContact",
    "smilePercentage",
    "speakingPercentage",
    "headMovement",
)


@lru_cache(maxsize=1)
def behavior_model():
    candidate = MODEL_DIR.parent / "active" / "research.json"
    if candidate.is_file():
        try:
            return "ready", research.load(candidate), ["windows"]
        except Exception:
            logging.exception("Invalid research model")
            return "load_error", None, None
    path = MODEL_DIR / "behavior_model.pkl"
    manifest = MODEL_DIR / "feature_columns.pkl"
    if not path.is_file():
        return "missing_model", None, None
    try:
        import joblib
        import pandas as pd

        clf = joblib.load(path)
        embedded = list(getattr(clf, "feature_names_in_", []))
        columns = list(joblib.load(manifest)) if manifest.is_file() else embedded
        if not columns:
            return "missing_columns", None, None
        if (
            len(columns) != len(FEATURES)
            or set(columns) != set(FEATURES)
            or (embedded and embedded != columns)
        ):
            return "incompatible_columns", None, None
        if getattr(clf, "n_outputs_", len(getattr(clf, "estimators_", []))) != 4:
            return "incompatible_model", None, None
        return "ready", clf, columns
    except ImportError:
        logging.exception("Missing classifier dependency")
        return "missing_dependency", None, None
    except Exception:
        logging.exception("Behavior model failed to load")
        return "load_error", None, None


def analyze(features):
    state, clf, columns = behavior_model()
    if state != "ready":
        return state, None
    if columns == ["windows"]:
        if not features or not features.get("windows"):
            return "insufficient_windows", None
        try:
            return "ready", research.predict(clf, features["windows"])
        except ValueError:
            return "prediction_error", None
    if not features or any(features.get(k) is None for k in columns):
        return "no_face_data", None
    try:
        import pandas as pd

        values = clf.predict(
            pd.DataFrame([[features[k] for k in columns]], columns=columns)
        )[0]
        if len(values) != 4 or any(x not in (0, 1, 2, 3) for x in values):
            return "unsupported_labels", None
        return "ready", dict(zip(TARGETS, map(int, values)))
    except Exception:
        logging.exception("Behavior prediction failed")
        return "prediction_error", None


def predict(features):
    return analyze(features)[1]
