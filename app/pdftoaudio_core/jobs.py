from __future__ import annotations

import json
import re
import shutil
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


BOOK_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")


@dataclass(frozen=True)
class JobPaths:
    root: Path
    book: str
    job_dir: Path
    source_dir: Path
    text_dir: Path
    reports_dir: Path
    cleanup_dir: Path
    chunks_dir: Path
    audio_dir: Path
    manifest_path: Path
    source_pdf: Path
    raw_text: Path
    sanitized_text: Path
    cleaned_text: Path
    sanitize_report: Path
    line_map_report: Path
    review_report: Path
    chunk_report: Path
    synthesize_report: Path
    cleanup_sections: Path
    cleanup_report: Path
    cleanup_markdown: Path
    tts_validation_report: Path
    finalize_report: Path
    final_audio: Path
    book_metadata: Path
    chapters_manifest: Path
    final_m4b: Path
    finalize_ffmetadata: Path


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def validate_book_name(book: str) -> None:
    if not BOOK_RE.match(book):
        raise ValueError(
            "Book names may contain letters, numbers, dots, underscores, and hyphens."
        )


def resolve_job(project_root: Path, book: str) -> JobPaths:
    validate_book_name(book)
    root = project_root.resolve()
    job_dir = root / "jobs" / book
    source_dir = job_dir / "source"
    text_dir = job_dir / "text"
    reports_dir = job_dir / "reports"
    cleanup_dir = job_dir / "cleanup"
    chunks_dir = job_dir / "chunks"
    audio_dir = job_dir / "audio"
    return JobPaths(
        root=root,
        book=book,
        job_dir=job_dir,
        source_dir=source_dir,
        text_dir=text_dir,
        reports_dir=reports_dir,
        cleanup_dir=cleanup_dir,
        chunks_dir=chunks_dir,
        audio_dir=audio_dir,
        manifest_path=job_dir / "manifest.json",
        source_pdf=source_dir / "original.pdf",
        raw_text=text_dir / "raw.txt",
        sanitized_text=text_dir / "sanitized.txt",
        cleaned_text=text_dir / "cleaned.txt",
        sanitize_report=reports_dir / "sanitize.json",
        line_map_report=reports_dir / "line-map.json",
        review_report=reports_dir / "review.json",
        chunk_report=reports_dir / "chunk.json",
        synthesize_report=reports_dir / "synthesize.json",
        cleanup_sections=cleanup_dir / "sections.json",
        cleanup_report=reports_dir / "cleanup.json",
        cleanup_markdown=reports_dir / "cleanup.md",
        tts_validation_report=reports_dir / "tts-validation.json",
        finalize_report=reports_dir / "finalize.json",
        final_audio=audio_dir / "final.mp3",
        book_metadata=job_dir / "book.json",
        chapters_manifest=job_dir / "chapters.json",
        final_m4b=audio_dir / "final.m4b",
        finalize_ffmetadata=reports_dir / "finalize-chapters.ffmetadata",
    )


def ensure_job_dirs(paths: JobPaths) -> None:
    for directory in (
        paths.source_dir,
        paths.text_dir,
        paths.reports_dir,
        paths.cleanup_dir,
        paths.chunks_dir,
        paths.audio_dir,
    ):
        directory.mkdir(parents=True, exist_ok=True)


def atomic_write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_name(f".{path.name}.tmp")
    tmp_path.write_text(content, encoding="utf-8")
    tmp_path.replace(path)


def atomic_write_json(path: Path, data: dict[str, Any]) -> None:
    atomic_write_text(path, json.dumps(data, indent=2, sort_keys=True) + "\n")


def manifest_template(book: str) -> dict[str, Any]:
    now = utc_now()
    return {
        "book": book,
        "created_at": now,
        "updated_at": now,
        "source_pdf": "source/original.pdf",
        "settings": {
            "chunk_size": 4900,
            "cleanup_mode": None,
            "tts_provider": None,
            "voice": None,
        },
        "steps": {},
    }


def load_manifest(paths: JobPaths) -> dict[str, Any]:
    if not paths.manifest_path.exists():
        raise FileNotFoundError(f"Missing manifest: {paths.manifest_path}")
    return json.loads(paths.manifest_path.read_text(encoding="utf-8"))


def save_manifest(paths: JobPaths, manifest: dict[str, Any]) -> None:
    manifest["updated_at"] = utc_now()
    atomic_write_json(paths.manifest_path, manifest)


def update_step(
    paths: JobPaths,
    step: str,
    status: str,
    output: str | None = None,
    error: str | None = None,
) -> dict[str, Any]:
    manifest = load_manifest(paths)
    manifest.setdefault("steps", {})[step] = {
        "status": status,
        "output": output,
        "error": error,
        "updated_at": utc_now(),
    }
    save_manifest(paths, manifest)
    return manifest


def init_job(
    project_root: Path,
    book: str,
    source_pdf: Path,
    force: bool = False,
) -> dict[str, Any]:
    source_pdf = source_pdf.expanduser().resolve()
    if not source_pdf.exists():
        raise FileNotFoundError(f"Missing source PDF: {source_pdf}")

    paths = resolve_job(project_root, book)
    if paths.manifest_path.exists() and load_manifest(paths).get("source_kind") == "text":
        raise FileExistsError("Job contains imported text; use a new book name for a PDF.")
    ensure_job_dirs(paths)

    if paths.source_pdf.exists() and not force:
        raise FileExistsError(f"Job already has source PDF: {paths.source_pdf}")

    shutil.copyfile(source_pdf, paths.source_pdf)
    manifest = manifest_template(book)
    atomic_write_json(paths.manifest_path, manifest)
    update_step(paths, "init", "ok", output="source/original.pdf")
    return load_manifest(paths)


def import_text_job(project_root: Path, book: str, source_text: Path) -> dict[str, Any]:
    paths = resolve_job(project_root, book)
    if paths.job_dir.exists():
        raise FileExistsError(f"Job already exists: {paths.job_dir}. Use a new book name.")
    source_text = source_text.expanduser().resolve()
    if not source_text.is_file():
        raise FileNotFoundError(f"Missing text file or not a regular file: {source_text}")
    original = source_text.read_bytes()
    try:
        text = original.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ValueError("Text input must use UTF-8 encoding.") from exc
    if not text.strip():
        raise ValueError("Text input is empty or contains only whitespace.")

    paths.job_dir.mkdir(parents=True, exist_ok=False)
    ensure_job_dirs(paths)
    (paths.source_dir / "original.txt").write_bytes(original)
    atomic_write_text(paths.cleaned_text, text)
    manifest = manifest_template(book)
    manifest.update({
        "source_kind": "text",
        "source_text": "source/original.txt",
        "source_pdf": None,
    })
    atomic_write_json(paths.manifest_path, manifest)
    update_step(paths, "import-text", "ok", output="text/cleaned.txt")
    return load_manifest(paths)


STATUS_FILES = (
    ("source/original.pdf", "source_pdf"),
    ("text/raw.txt", "raw_text"),
    ("text/sanitized.txt", "sanitized_text"),
    ("reports/sanitize.json", "sanitize_report"),
    ("reports/line-map.json", "line_map_report"),
    ("reports/review.json", "review_report"),
    ("text/cleaned.txt", "cleaned_text"),
    ("reports/cleanup.json", "cleanup_report"),
    ("book.json", "book_metadata"),
    ("chapters.json", "chapters_manifest"),
    ("reports/tts-validation.json", "tts_validation_report"),
    ("reports/chunk.json", "chunk_report"),
    ("reports/synthesize.json", "synthesize_report"),
    ("audio/final.mp3", "final_audio"),
    ("audio/final.m4b", "final_m4b"),
    ("reports/finalize.json", "finalize_report"),
)


def next_command(paths: JobPaths) -> str | None:
    manifest = load_manifest(paths) if paths.manifest_path.exists() else {}
    if manifest.get("source_kind") == "text":
        if not paths.cleaned_text.exists():
            raise FileNotFoundError(
                f"Missing imported text: {paths.cleaned_text}. Restore UTF-8 text "
                f"without a BOM from {paths.source_dir / 'original.txt'}."
            )
    else:
        if not paths.source_pdf.exists():
            return f"pdftoaudio init {paths.book} <path-to-pdf>"
        if not paths.raw_text.exists():
            return f"pdftoaudio extract {paths.book}"
        if not paths.sanitized_text.exists():
            return f"pdftoaudio sanitize {paths.book}"
        if not paths.review_report.exists():
            return f"pdftoaudio review {paths.book}"
    if not paths.cleaned_text.exists():
        if paths.chunk_report.exists():
            if not paths.synthesize_report.exists():
                return f"pdftoaudio synthesize {paths.book} --provider google"
            return None
        return f"pdftoaudio clean {paths.book} --mode codex"
    if not paths.chapters_manifest.exists() and not paths.chunk_report.exists():
        return f"pdftoaudio chapters {paths.book}"
    if not paths.chunk_report.exists():
        return f"pdftoaudio chunk {paths.book}"
    if not paths.synthesize_report.exists():
        return f"pdftoaudio synthesize {paths.book} --provider google"
    if not paths.finalize_report.exists() or not paths.final_audio.exists():
        return f"pdftoaudio finalize {paths.book}"
    if manifest.get("settings", {}).get("m4b_enabled", True) and not paths.final_m4b.exists():
        return f"pdftoaudio finalize {paths.book}"
    return None


def inspect_status(paths: JobPaths) -> dict[str, Any]:
    manifest = load_manifest(paths) if paths.manifest_path.exists() else None
    files: dict[str, str] = {}
    text_source = manifest is not None and manifest.get("source_kind") == "text"
    if text_source:
        files["source/original.txt"] = "ok" if (paths.source_dir / "original.txt").exists() else "missing"
    for display_path, attr_name in STATUS_FILES:
        if text_source and attr_name in {
            "source_pdf", "raw_text", "sanitized_text", "sanitize_report",
            "line_map_report", "review_report", "cleanup_report",
        }:
            continue
        files[display_path] = "ok" if getattr(paths, attr_name).exists() else "missing"

    return {
        "book": paths.book,
        "job_dir": str(paths.job_dir),
        "manifest": manifest,
        "files": files,
        "next_command": next_command(paths),
    }
