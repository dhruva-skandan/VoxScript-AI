
import os
import time
import logging
from threading import Lock

import numpy as np

MODEL_SIZE = os.getenv("WHISPER_MODEL", "small")

_model = None
_lock = Lock()

log = logging.getLogger("voxscript")


def get_model():
    global _model

    with _lock:
        if _model is None:
            from faster_whisper import WhisperModel

            _model = WhisperModel(
                MODEL_SIZE,
                device=os.getenv("WHISPER_DEVICE", "cpu"),
                compute_type=os.getenv("WHISPER_COMPUTE", "int8"),
            )

    return _model


def transcribe(pcm16: bytes, language: str = "auto"):
    start = time.perf_counter()

    if not pcm16 or len(pcm16) % 2:
        return "", language

    audio = (
        np.frombuffer(pcm16, dtype=np.int16)
        .astype(np.float32) / 32768.0
    )

    if len(audio) < 8000:
        return "", language

    prompts = {
        "en": (
            "Python, FastAPI, VoxScript, "
            "artificial intelligence, machine learning."
        ),
        "hi":(
            "नमस्ते। आप कैसे हैं? "
            "आज मौसम बहुत अच्छा है। "
            "मुझे हिंदी भाषा बोलना पसंद है।"
        ),
        "auto": (
            "आज हमारी project meeting है। "
            "हमें assignment complete करना है। "
            "Hindi and English multilingual transcription."
        ),
    }

    segments, info = get_model().transcribe(
        audio,
        language=None if language == "auto" else language,
        task="transcribe",
        initial_prompt=prompts.get(language),
        beam_size=5,
        temperature=0.0,
        vad_filter=True,
        vad_parameters={
            "min_silence_duration_ms": 500,
            "speech_pad_ms": 400,
        },
        condition_on_previous_text=False,
        no_speech_threshold=0.6,
    )

    text = " ".join(
        segment.text.strip()
        for segment in segments
    ).strip()

    elapsed = time.perf_counter() - start
    duration = len(audio) / 16000

    print(
        f"Audio: {duration:.2f}s | "
        f"Processing: {elapsed:.2f}s | "
        f"Language: {info.language}"
    )

    return text, info.language
