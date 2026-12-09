
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np
import pytest

from app.stt import transcribe


def test_empty_audio():
    text, language = transcribe(b"", "en")

    assert text == ""
    assert language == "en"


def test_invalid_audio():
    text, language = transcribe(b"\x00", "en")

    assert text == ""


def test_short_audio():
    audio = np.zeros(1000, dtype=np.int16).tobytes()

    text, language = transcribe(audio, "en")

    assert text == ""


@pytest.mark.parametrize(
    "mode, detected, expected",
    [
        ("en", "en", "Hello world."),
        ("hi", "hi", "नमस्ते दुनिया।"),
        ("auto", "hi", "आज हमारी project meeting है।"),
    ],
)
def test_language_transcription(mode, detected, expected):
    audio = np.ones(16000, dtype=np.int16).tobytes()

    with patch("app.stt.get_model") as mock_model:
        segments = [SimpleNamespace(text=expected)]
        info = SimpleNamespace(language=detected)

        mock_model.return_value.transcribe.return_value = (
            segments,
            info,
        )

        text, language = transcribe(audio, mode)

        assert text == expected
        assert language == detected

        kwargs = (
            mock_model.return_value.transcribe.call_args.kwargs
        )

        assert kwargs["task"] == "transcribe"
        assert kwargs["vad_filter"] is True
        assert kwargs["language"] == (
            None if mode == "auto" else mode
        )
