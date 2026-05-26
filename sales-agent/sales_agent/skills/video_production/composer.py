from __future__ import annotations

import subprocess
from pathlib import Path


class VideoComposer:
    def compose(
        self,
        image_paths: list[Path],
        durations: list[float],
        audio_path: Path,
        output_path: Path,
        fps: int,
        log: list[str],
    ) -> Path:
        raise NotImplementedError


class FFmpegVideoComposer(VideoComposer):
    def compose(
        self,
        image_paths: list[Path],
        durations: list[float],
        audio_path: Path,
        output_path: Path,
        fps: int,
        log: list[str],
    ) -> Path:
        concat_path = output_path.parent / "slides.ffconcat"
        concat_path.write_text(_concat_file(image_paths, durations), encoding="utf-8")
        command = [
            "ffmpeg",
            "-y",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            str(concat_path),
            "-i",
            str(audio_path),
            "-vf",
            "scale=trunc(iw/2)*2:trunc(ih/2)*2",
            "-r",
            str(fps),
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-shortest",
            str(output_path),
        ]
        try:
            completed = subprocess.run(command, capture_output=True, text=True, check=True)
            if completed.stderr:
                log.append("FFmpeg completed with diagnostic output.")
        except (OSError, subprocess.CalledProcessError) as exc:
            log.append(f"FFmpeg unavailable or failed: {exc}")
            output_path.write_bytes(b"MOCK MP4 PLACEHOLDER\nFFmpeg composition failed; see video_production.log.\n")
        return output_path


def _concat_file(image_paths: list[Path], durations: list[float]) -> str:
    lines: list[str] = ["ffconcat version 1.0"]
    for path, duration in zip(image_paths, durations):
        safe_path = path.resolve().as_posix().replace("'", r"'\''")
        lines.append(f"file '{safe_path}'")
        lines.append(f"duration {duration:.3f}")
    if image_paths:
        safe_path = image_paths[-1].resolve().as_posix().replace("'", r"'\''")
        lines.append(f"file '{safe_path}'")
    return "\n".join(lines) + "\n"
