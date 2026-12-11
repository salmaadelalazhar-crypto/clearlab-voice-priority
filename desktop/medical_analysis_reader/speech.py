"""Offline Piper speech generation and bundled voice discovery."""

from __future__ import annotations

from pathlib import Path
import wave

from .documents import resource_path


class SpeechError(Exception):
    """A local speech voice could not be loaded or used."""


VOICE_LABELS = {
    "en_US-lessac-medium": "English — Lessac",
    "ar_JO-kareem-medium": "العربية — كريم",
}


def available_voices(language: str) -> list[tuple[str, Path]]:
    """Return installed voices for the selected language, if any."""
    voice_dir = resource_path(Path("assets") / "voices")
    if not voice_dir.is_dir():
        return []

    voices: list[tuple[str, Path]] = []
    for model in sorted(voice_dir.glob("*.onnx")):
        if language == "ar" and model.name.startswith("ar_"):
            label = VOICE_LABELS.get(model.stem, model.stem)
            voices.append((label, model))
        elif language == "en" and model.name.startswith("en_"):
            label = VOICE_LABELS.get(model.stem, model.stem)
            voices.append((label, model))
    return voices


def create_audio(text: str, voice_path: str | Path, destination: str | Path) -> Path:
    """Synthesize a WAV file locally on CPU using a Piper ONNX voice."""
    try:
        from piper import PiperVoice

        voice = PiperVoice.load(str(voice_path), use_cuda=False)
        output = Path(destination)
        output.parent.mkdir(parents=True, exist_ok=True)
        with wave.open(str(output), "wb") as wav_file:
            voice.synthesize_wav(text, wav_file)
        if not output.is_file() or output.stat().st_size <= 44:
            raise SpeechError("SPEECH_FAILED")
        return output
    except SpeechError:
        raise
    except Exception as error:
        raise SpeechError("SPEECH_FAILED") from error