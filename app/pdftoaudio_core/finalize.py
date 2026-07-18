from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path
from typing import Any, Callable

from .jobs import (
    JobPaths,
    atomic_write_json,
    atomic_write_text,
    load_manifest,
    save_manifest,
    update_step,
    utc_now,
)
from .m4b import create_m4b


CommandRunner = Callable[[list[str]], subprocess.CompletedProcess[str]]


def _default_runner(command: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(command, text=True, capture_output=True, check=False)


def _ordered_audio(paths: JobPaths, report: dict[str, Any]) -> list[Path]:
    ordered: list[Path] = []
    seen: set[Path] = set()
    for entry in report.get("chunks", []):
        if entry.get("status") == "empty":
            continue
        relative = entry.get("audio")
        if not relative:
            raise ValueError("Synthesis report entry is missing an audio path")
        audio_path = paths.job_dir / relative
        if audio_path in seen:
            raise ValueError(f"Duplicate audio segment: {relative}")
        if not audio_path.exists():
            raise FileNotFoundError(f"Missing audio segment: {audio_path}")
        if audio_path.stat().st_size == 0:
            raise ValueError(f"Empty audio segment: {audio_path}")
        seen.add(audio_path)
        ordered.append(audio_path)
    if not ordered:
        raise ValueError("No synthesized audio segments are available to finalize")
    return ordered


def _concat_line(path: Path) -> str:
    escaped = str(path.resolve()).replace("'", "'\\''")
    return f"file '{escaped}'"


def finalize_job(
    paths: JobPaths,
    force: bool = False,
    runner: CommandRunner | None = None,
    create_m4b_output: bool = True,
    cover: Path | None = None,
) -> dict[str, Any]:
    if not paths.synthesize_report.exists():
        raise FileNotFoundError(f"Missing synthesis report: {paths.synthesize_report}")
    if (paths.final_audio.exists() or paths.finalize_report.exists() or (create_m4b_output and paths.final_m4b.exists())) and not force:
        raise FileExistsError(f"Final audio already exists: {paths.final_audio}")
    command_runner = runner or _default_runner
    if runner is None:
        for executable in ("ffmpeg", "ffprobe"):
            if shutil.which(executable) is None:
                raise FileNotFoundError(f"Missing executable: {executable}")
    synthesis = json.loads(paths.synthesize_report.read_text(encoding="utf-8"))
    audio_files = _ordered_audio(paths, synthesis)
    concat_path = paths.reports_dir / "finalize-concat.txt"
    atomic_write_text(concat_path, "\n".join(_concat_line(path) for path in audio_files) + "\n")
    tmp_output = paths.final_audio.with_name(".final.tmp.mp3")
    tmp_output.unlink(missing_ok=True)
    ffmpeg_command = [
        "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
        "-f", "concat", "-safe", "0", "-i", str(concat_path),
        "-c", "copy", str(tmp_output),
    ]
    try:
        result = command_runner(ffmpeg_command)
        if result.returncode != 0 or not tmp_output.exists() or tmp_output.stat().st_size == 0:
            raise RuntimeError(result.stderr.strip() or "ffmpeg did not create final audio")
        probe_command = [
            "ffprobe", "-v", "error", "-show_entries", "format=duration,size",
            "-of", "json", str(tmp_output),
        ]
        probe = command_runner(probe_command)
        if probe.returncode != 0:
            raise RuntimeError(probe.stderr.strip() or "ffprobe failed")
        metadata = json.loads(probe.stdout)["format"]
        duration = float(metadata["duration"])
        size = int(metadata["size"])
        if duration <= 0 or size <= 0:
            raise ValueError("Final audio has invalid duration or size")
        paths.audio_dir.mkdir(parents=True, exist_ok=True)
        tmp_output.replace(paths.final_audio)
        mp3_output = {
            "path": "audio/final.mp3",
            "codec": "mp3",
            "duration_seconds": duration,
            "size_bytes": size,
        }
        m4b_output = (
            create_m4b(paths, audio_files, synthesis, cover, command_runner)
            if create_m4b_output
            else None
        )
        report = {
            "schema_version": 2,
            "book": paths.book,
            "generated_at": utc_now(),
            "input": "audio/*.mp3",
            "output": "audio/final.mp3",
            "segments": len(audio_files),
            "inputs": [str(path.relative_to(paths.job_dir)) for path in audio_files],
            "duration_seconds": duration,
            "size_bytes": size,
            "ffmpeg": ffmpeg_command,
            "outputs": {"mp3": mp3_output, "m4b": m4b_output},
            "chapters": m4b_output["chapters"] if m4b_output else [],
            "m4b_enabled": create_m4b_output,
        }
        atomic_write_json(paths.finalize_report, report)
        manifest = load_manifest(paths)
        manifest.setdefault("settings", {})["m4b_enabled"] = create_m4b_output
        save_manifest(paths, manifest)
        update_step(paths, "finalize", "ok", output="audio/final.mp3")
        return report
    except Exception as exc:
        tmp_output.unlink(missing_ok=True)
        update_step(paths, "finalize", "error", error=str(exc))
        raise
