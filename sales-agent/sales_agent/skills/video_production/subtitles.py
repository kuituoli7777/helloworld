from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class SubtitleCue:
    index: int
    start: float
    end: float
    text: str


def build_subtitles(notes: list[str], page_durations: list[float]) -> tuple[str, list[SubtitleCue]]:
    cues: list[SubtitleCue] = []
    current = 0.0
    for note, duration in zip(notes, page_durations):
        chunks = split_subtitle_text(note)
        if not chunks:
            current += duration
            continue
        chunk_duration = duration / len(chunks)
        for chunk in chunks:
            start = current
            end = current + chunk_duration
            cues.append(SubtitleCue(len(cues) + 1, start, end, chunk))
            current = end
    return _render_srt(cues), cues


def split_subtitle_text(text: str, max_chars: int = 22) -> list[str]:
    rough_parts = [part.strip() for part in re.split(r"[。！？!?；;，,]\s*", text) if part.strip()]
    chunks: list[str] = []
    for part in rough_parts:
        while len(part) > max_chars:
            chunks.append(part[:max_chars])
            part = part[max_chars:]
        if part:
            chunks.append(part)
    return chunks


def _render_srt(cues: list[SubtitleCue]) -> str:
    blocks = []
    for cue in cues:
        blocks.append(f"{cue.index}\n{_fmt(cue.start)} --> {_fmt(cue.end)}\n{cue.text}\n")
    return "\n".join(blocks)


def _fmt(seconds: float) -> str:
    millis = int(round(seconds * 1000))
    hours, rem = divmod(millis, 3_600_000)
    minutes, rem = divmod(rem, 60_000)
    secs, ms = divmod(rem, 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{ms:03d}"
