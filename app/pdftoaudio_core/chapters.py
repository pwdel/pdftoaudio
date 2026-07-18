from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any

from .jobs import JobPaths, atomic_write_json, update_step, utc_now


CHAPTER_TYPES = frozenset(
    {
        "testimonials",
        "title",
        "copyright",
        "dedication",
        "contents",
        "preface",
        "acknowledgements",
        "introduction",
        "chapter",
        "appendix",
        "other",
    }
)
FRONT_MATTER_TYPES = frozenset(
    {
        "testimonials",
        "title",
        "copyright",
        "dedication",
        "contents",
        "preface",
        "acknowledgements",
        "introduction",
    }
)

HEADING_RULES: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("testimonials", re.compile(r"^(?:praise for|what others(?: in .+)? say|what others say)", re.I)),
    ("copyright", re.compile(r"^copyright(?: notice)?$", re.I)),
    ("dedication", re.compile(r"^dedication$", re.I)),
    ("contents", re.compile(r"^(?:table of )?contents$", re.I)),
    ("preface", re.compile(r"^(?:preface|foreword)$", re.I)),
    ("acknowledgements", re.compile(r"^acknowledg(?:e)?ments$", re.I)),
    ("introduction", re.compile(r"^introduction$", re.I)),
    ("appendix", re.compile(r"^appendix\s+[A-Z0-9]+(?:\s*[:.\-]\s*.+)?$", re.I)),
    ("chapter", re.compile(r"^chapter\s+\d+(?:\s*[:.\-]\s*.+)?$", re.I)),
    ("chapter", re.compile(r"^\d+\s*[:.\-]\s*\S.+$")),
    ("chapter", re.compile(r"^\d+\s+[A-Z][^\n]{2,}$")),
)


def source_digest(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _classify_heading(line: str) -> tuple[str, str] | None:
    title = re.sub(r"^#{1,6}\s+", "", line.strip()).strip()
    if not title or len(title) > 160:
        return None
    for chapter_type, pattern in HEADING_RULES:
        if pattern.match(title):
            return title, chapter_type
    return None


def detect_chapter_boundaries(text: str) -> list[dict[str, Any]]:
    if not text.strip():
        raise ValueError("Cleaned text is empty")
    lines = list(re.finditer(r".*(?:\n|\Z)", text))
    boundaries: list[dict[str, Any]] = []
    for index, match in enumerate(lines):
        raw = match.group(0).rstrip("\r\n")
        classified = _classify_heading(raw)
        if classified is None:
            continue
        previous_blank = index == 0 or not lines[index - 1].group(0).strip()
        next_blank = index == len(lines) - 1 or not lines[index + 1].group(0).strip()
        markdown = raw.lstrip().startswith("#")
        if not markdown and not (previous_blank and next_blank):
            continue
        title, chapter_type = classified
        boundaries.append(
            {
                "title": title,
                "type": chapter_type,
                "start_character": match.start(),
            }
        )

    if not boundaries or boundaries[0]["start_character"] != 0:
        boundaries.insert(
            0,
            {"title": "Opening", "type": "other", "start_character": 0},
        )

    chapters: list[dict[str, Any]] = []
    for index, boundary in enumerate(boundaries):
        end = boundaries[index + 1]["start_character"] if index + 1 < len(boundaries) else len(text)
        if not text[boundary["start_character"]:end].strip():
            continue
        chapters.append(
            {
                "id": f"{len(chapters) + 1:03}",
                "title": boundary["title"],
                "type": boundary["type"],
                "included": True,
                "start_character": boundary["start_character"],
                "end_character": end,
                "source_sha256": source_digest(
                    text[boundary["start_character"]:end]
                ),
            }
        )
    return chapters


def _read_plan(paths: JobPaths) -> dict[str, Any]:
    try:
        return json.loads(paths.chapters_manifest.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid chapter JSON: {exc}") from exc


def validate_chapter_plan(paths: JobPaths, text: str | None = None) -> dict[str, Any]:
    if not paths.chapters_manifest.exists():
        raise FileNotFoundError(f"Missing chapter plan: {paths.chapters_manifest}")
    source = text if text is not None else paths.cleaned_text.read_text(encoding="utf-8")
    plan = _read_plan(paths)
    if plan.get("schema_version") != 1:
        raise ValueError("Chapter plan must use schema version 1")
    if plan.get("source_sha256") != source_digest(source):
        raise ValueError("Chapter plan is stale for text/cleaned.txt")
    chapters = plan.get("chapters")
    if not isinstance(chapters, list) or not chapters:
        raise ValueError("Chapter plan must contain chapters")
    expected_start = 0
    ids: set[str] = set()
    for chapter in chapters:
        chapter_id = chapter.get("id")
        if not isinstance(chapter_id, str) or not chapter_id or chapter_id in ids:
            raise ValueError("Chapter IDs must be unique nonempty strings")
        ids.add(chapter_id)
        title = chapter.get("title")
        if not isinstance(title, str) or not title.strip():
            raise ValueError("Each chapter must have a nonempty title")
        if chapter.get("type") not in CHAPTER_TYPES:
            raise ValueError(f"Invalid chapter type: {chapter.get('type')}")
        if not isinstance(chapter.get("included"), bool):
            raise ValueError("Each chapter included value must be boolean")
        start = chapter.get("start_character")
        end = chapter.get("end_character")
        if not isinstance(start, int) or not isinstance(end, int) or start != expected_start or end <= start:
            raise ValueError("Chapter ranges must be contiguous and increasing")
        if end > len(source) or not source[start:end].strip():
            raise ValueError("Chapter ranges must cover nonblank cleaned text")
        if chapter.get("source_sha256") != source_digest(source[start:end]):
            raise ValueError(f"Chapter {chapter_id} source range digest does not match")
        expected_start = end
    if expected_start != len(source):
        raise ValueError("Chapter ranges must be contiguous through the cleaned text")
    return plan


def _default_book_metadata(book: str) -> dict[str, Any]:
    title = " ".join(part.capitalize() for part in re.split(r"[-_.]+", book) if part)
    return {
        "schema_version": 1,
        "title": title,
        "authors": [],
        "narrator": "Google en-US-Casual-K",
        "description": "",
        "language": "en-US",
        "genre": "Audiobook",
        "cover": None,
    }


def plan_chapters(
    paths: JobPaths,
    force: bool = False,
    exclude_front_matter: bool = False,
) -> dict[str, Any]:
    if not paths.cleaned_text.exists():
        raise FileNotFoundError(f"Missing cleaned text: {paths.cleaned_text}")
    if paths.chapters_manifest.exists() and not force:
        raise FileExistsError(f"Chapter plan already exists: {paths.chapters_manifest}")
    text = paths.cleaned_text.read_text(encoding="utf-8")
    chapters = detect_chapter_boundaries(text)
    if exclude_front_matter:
        for chapter in chapters:
            if chapter["type"] in FRONT_MATTER_TYPES:
                chapter["included"] = False
    plan = {
        "schema_version": 1,
        "book": paths.book,
        "generated_at": utc_now(),
        "source": "text/cleaned.txt",
        "source_sha256": source_digest(text),
        "chapters": chapters,
    }
    atomic_write_json(paths.chapters_manifest, plan)
    if not paths.book_metadata.exists():
        atomic_write_json(paths.book_metadata, _default_book_metadata(paths.book))
    validate_chapter_plan(paths, text)
    included = sum(1 for chapter in chapters if chapter["included"])
    report = {
        "chapters": len(chapters),
        "included": included,
        "excluded": len(chapters) - included,
    }
    update_step(paths, "chapters", "ok", output="chapters.json")
    return report
