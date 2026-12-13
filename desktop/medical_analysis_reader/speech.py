"""Offline Piper speech generation, MP3 export, and bundled voice discovery."""

from __future__ import annotations

from itertools import chain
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


def _output_base(destination: str | Path) -> Path:
    path = Path(destination)
    return path.with_suffix("") if path.suffix.lower() in {".mp3", ".wav"} else path


def _write_wav(voice, text: str, output: Path) -> Path:
    try:
        output.parent.mkdir(parents=True, exist_ok=True)
        with wave.open(str(output), "wb") as wav_file:
            voice.synthesize_wav(text, wav_file)
        if not output.is_file() or output.stat().st_size <= 44:
            raise SpeechError("SPEECH_FAILED")
        return output
    except Exception:
        output.unlink(missing_ok=True)
        raise


def _write_mp3(voice, text: str, output: Path, encoder_module) -> Path:
    chunks = iter(voice.synthesize(text))
    try:
        first_chunk = next(chunks)
    except StopIteration as error:
        raise SpeechError("SPEECH_FAILED") from error

    encoder = encoder_module.Encoder()
    encoder.set_in_sample_rate(first_chunk.sample_rate)
    encoder.set_channels(first_chunk.sample_channels)
    encoder.set_bit_rate(64)
    encoder.set_quality(5)

    try:
        output.parent.mkdir(parents=True, exist_ok=True)
        with output.open("wb") as mp3_file:
            for chunk in chain((first_chunk,), chunks):
                if (
                    chunk.sample_rate != first_chunk.sample_rate
                    or chunk.sample_channels != first_chunk.sample_channels
                ):
                    raise SpeechError("SPEECH_FAILED")
                encoded = encoder.encode(chunk.audio_int16_bytes)
                if encoded:
                    mp3_file.write(encoded)
            mp3_file.write(encoder.flush())
        if not output.is_file() or output.stat().st_size == 0:
            raise SpeechError("SPEECH_FAILED")
        return output
    except Exception:
        output.unlink(missing_ok=True)
        raise


def create_audio(text: str, voice_path: str | Path, destination: str | Path) -> Path:
    """Synthesize locally on CPU; prefer streaming MP3, falling back only without lameenc."""
    try:
        from piper_tts import PiperVoice

        voice = PiperVoice.load(str(voice_path), use_cuda=False)
        base = _output_base(destination)
        try:
            import lameenc
        except ImportError:
            return _write_wav(voice, text, base.with_suffix(".wav"))
        return _write_mp3(voice, text, base.with_suffix(".mp3"), lameenc)
    except SpeechError:
        raise
    except Exception as error:
        raise SpeechError("SPEECH_FAILED") from error