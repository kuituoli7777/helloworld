from __future__ import annotations

import shutil
import wave
from pathlib import Path


class TTSProvider:
    def synthesize(self, text: str, output_path: Path, duration_seconds: float, voice_style: str = "") -> Path:
        raise NotImplementedError


class MockTTSProvider(TTSProvider):
    """Generates silent audio so the video pipeline stays testable without real TTS."""

    def synthesize(self, text: str, output_path: Path, duration_seconds: float, voice_style: str = "") -> Path:
        _write_silent_wav(output_path, duration_seconds)
        return output_path


class ProvidedAudioTTSProvider(TTSProvider):
    def __init__(self, narration_path: Path):
        self.narration_path = narration_path

    def synthesize(self, text: str, output_path: Path, duration_seconds: float, voice_style: str = "") -> Path:
        shutil.copyfile(self.narration_path, output_path)
        return output_path


def _write_silent_wav(path: Path, seconds: float) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    framerate = 16_000
    frame_count = max(1, int(framerate * seconds))
    frames = b"\x00\x00" * frame_count
    with wave.open(str(path), "wb") as file:
        file.setnchannels(1)
        file.setsampwidth(2)
        file.setframerate(framerate)
        file.writeframes(frames)
