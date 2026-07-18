from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any, Callable

from .jobs import JobPaths, atomic_write_text


CommandRunner = Callable[[list[str]], subprocess.CompletedProcess[str]]


def _run_json(command: list[str], runner: CommandRunner) -> dict[str, Any]:
    result = runner(command)
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or f"Command failed: {command[0]}")
    try:
        return json.loads(result.stdout)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid JSON from {command[0]}: {exc}") from exc


def probe_segment_durations(
    audio_files: list[Path], runner: CommandRunner
) -> list[float]:
    durations: list[float] = []
    for audio_file in audio_files:
        data = _run_json(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_entries",
                "format=duration",
                "-of",
                "json",
                str(audio_file),
            ],
            runner,
        )
        try:
            duration = float(data["format"]["duration"])
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError(f"Missing duration for audio segment: {audio_file}") from exc
        if duration <= 0:
            raise ValueError(f"Invalid duration for audio segment: {audio_file}")
        durations.append(duration)
    return durations


def build_timed_chapters(
    entries: list[dict[str, Any]], durations: list[float]
) -> list[dict[str, Any]]:
    if len(entries) != len(durations):
        raise ValueError("Synthesis entries and duration count do not match")
    chapters: list[dict[str, Any]] = []
    elapsed_ms = 0
    for entry, duration in zip(entries, durations):
        duration_ms = max(1, round(duration * 1000))
        chapter_id = str(entry.get("chapter_id") or "book")
        title = str(entry.get("chapter_title") or "Book")
        chapter_type = str(entry.get("chapter_type") or "other")
        if not chapters or chapters[-1]["id"] != chapter_id:
            chapters.append(
                {
                    "id": chapter_id,
                    "title": title,
                    "type": chapter_type,
                    "start_ms": elapsed_ms,
                    "end_ms": elapsed_ms + duration_ms,
                }
            )
        else:
            if chapters[-1]["title"] != title:
                raise ValueError(f"Conflicting title for chapter {chapter_id}")
            chapters[-1]["end_ms"] += duration_ms
        elapsed_ms += duration_ms
    return chapters


def _escape(value: Any) -> str:
    return (
        str(value)
        .replace("\\", "\\\\")
        .replace("=", "\\=")
        .replace(";", "\\;")
        .replace("#", "\\#")
        .replace("\n", "\\\n")
    )


def render_ffmetadata(
    book: dict[str, Any], chapters: list[dict[str, Any]]
) -> str:
    authors = book.get("authors") or []
    if not isinstance(authors, list) or not all(isinstance(author, str) for author in authors):
        raise ValueError("book.json authors must be a list of strings")
    author_text = " & ".join(author.strip() for author in authors if author.strip())
    tags = {
        "title": book.get("title", "Audiobook"),
        "artist": author_text,
        "album_artist": author_text,
        "composer": book.get("narrator", ""),
        "comment": book.get("description", ""),
        "description": book.get("description", ""),
        "genre": book.get("genre", "Audiobook"),
        "language": book.get("language", "en-US"),
    }
    lines = [";FFMETADATA1"]
    lines.extend(f"{key}={_escape(value)}" for key, value in tags.items() if value)
    for chapter in chapters:
        lines.extend(
            [
                "",
                "[CHAPTER]",
                "TIMEBASE=1/1000",
                f"START={int(chapter['start_ms'])}",
                f"END={int(chapter['end_ms'])}",
                f"title={_escape(chapter['title'])}",
            ]
        )
    return "\n".join(lines) + "\n"


def _load_book(paths: JobPaths) -> dict[str, Any]:
    if paths.book_metadata.exists():
        try:
            book = json.loads(paths.book_metadata.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise ValueError(f"Invalid book metadata JSON: {exc}") from exc
        if book.get("schema_version") != 1:
            raise ValueError("book.json must use schema version 1")
        if not isinstance(book.get("title"), str) or not book["title"].strip():
            raise ValueError("book.json requires a nonempty title")
        return book
    return {
        "schema_version": 1,
        "title": paths.book.replace("-", " ").title(),
        "authors": [],
        "narrator": "",
        "description": "",
        "language": "en-US",
        "genre": "Audiobook",
        "cover": None,
    }


def _resolve_cover(paths: JobPaths, book: dict[str, Any], override: Path | None) -> Path | None:
    configured = override if override is not None else book.get("cover")
    if not configured:
        return None
    cover = Path(configured).expanduser()
    if not cover.is_absolute():
        cover = paths.job_dir / cover
    cover = cover.resolve()
    if not cover.exists():
        raise FileNotFoundError(f"Missing cover image: {cover}")
    if cover.suffix.lower() not in {".jpg", ".jpeg", ".png"}:
        raise ValueError("Cover image must be JPEG or PNG")
    return cover


def _validate_probe(
    probe: dict[str, Any], expected: list[dict[str, Any]], cover: Path | None
) -> tuple[float, int]:
    try:
        duration = float(probe["format"]["duration"])
        size = int(probe["format"]["size"])
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError("M4B probe is missing duration or size") from exc
    if duration <= 0 or size <= 0:
        raise ValueError("M4B has invalid duration or size")
    streams = probe.get("streams", [])
    if not any(stream.get("codec_type") == "audio" and stream.get("codec_name") == "aac" for stream in streams):
        raise ValueError("M4B must contain an AAC audio stream")
    if cover is not None and not any(
        stream.get("codec_type") == "video"
        and stream.get("disposition", {}).get("attached_pic") == 1
        for stream in streams
    ):
        raise ValueError("M4B is missing requested attached cover art")
    actual = probe.get("chapters", [])
    if len(actual) != len(expected):
        raise ValueError("M4B chapter count does not match expected chapters")
    previous_end = 0.0
    for wanted, found in zip(expected, actual):
        title = found.get("tags", {}).get("title")
        start = float(found.get("start_time", -1))
        end = float(found.get("end_time", -1))
        if title != wanted["title"]:
            raise ValueError("M4B chapter title or order does not match")
        if start < previous_end - 0.01 or end <= start:
            raise ValueError("M4B chapter timestamps are not monotonic")
        if abs(start - wanted["start_ms"] / 1000) > 0.02 or abs(end - wanted["end_ms"] / 1000) > 0.02:
            raise ValueError("M4B chapter timestamps do not match expected chapters")
        previous_end = end
    return duration, size


def create_m4b(
    paths: JobPaths,
    audio_files: list[Path],
    synthesis: dict[str, Any],
    cover: Path | None,
    runner: CommandRunner,
) -> dict[str, Any]:
    entries = [entry for entry in synthesis.get("chunks", []) if entry.get("status") != "empty"]
    if len(entries) != len(audio_files):
        raise ValueError("Synthesis report entries do not match audio files")
    book = _load_book(paths)
    cover_path = _resolve_cover(paths, book, cover)
    durations = probe_segment_durations(audio_files, runner)
    chapters = build_timed_chapters(entries, durations)
    atomic_write_text(paths.finalize_ffmetadata, render_ffmetadata(book, chapters))
    concat_path = paths.reports_dir / "finalize-concat.txt"
    tmp_output = paths.final_m4b.with_name(".final.tmp.m4b")
    tmp_output.unlink(missing_ok=True)
    command = [
        "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
        "-f", "concat", "-safe", "0", "-i", str(concat_path),
        "-f", "ffmetadata", "-i", str(paths.finalize_ffmetadata),
    ]
    if cover_path is not None:
        command.extend(["-i", str(cover_path)])
    command.extend(["-map", "0:a:0"])
    if cover_path is not None:
        command.extend(
            ["-map", "2:v:0", "-c:v", "copy", "-disposition:v:0", "attached_pic"]
        )
    command.extend(
        [
            "-map_metadata", "1", "-map_chapters", "1",
            "-c:a", "aac", "-b:a", "64k", "-f", "mp4", str(tmp_output),
        ]
    )
    try:
        result = runner(command)
        if result.returncode != 0 or not tmp_output.exists() or tmp_output.stat().st_size == 0:
            raise RuntimeError(result.stderr.strip() or "ffmpeg did not create M4B audio")
        probe_command = [
            "ffprobe", "-v", "error", "-show_entries",
            "format=duration,size:stream=index,codec_type,codec_name:stream_disposition=attached_pic:chapter=start_time,end_time:chapter_tags=title",
            "-of", "json", str(tmp_output),
        ]
        probe = _run_json(probe_command, runner)
        duration, size = _validate_probe(probe, chapters, cover_path)
        paths.audio_dir.mkdir(parents=True, exist_ok=True)
        tmp_output.replace(paths.final_m4b)
        return {
            "path": "audio/final.m4b",
            "codec": "aac",
            "bitrate": "64k",
            "duration_seconds": duration,
            "size_bytes": size,
            "cover": str(cover_path) if cover_path else None,
            "chapters": chapters,
            "ffmpeg": command,
            "ffprobe": probe_command,
        }
    except Exception:
        tmp_output.unlink(missing_ok=True)
        raise
