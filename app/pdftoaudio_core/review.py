from __future__ import annotations

import re
import unicodedata
from bisect import bisect_right
from collections import Counter
from typing import Any

from .jobs import JobPaths, atomic_write_json, update_step, utc_now


SENTENCE_RE = re.compile(r"[^.!?]+(?:[.!?]+|$)", re.MULTILINE)
LONG_SENTENCE_CHAR_LIMIT = 500
WATERMARK_RE = re.compile(r"prepared\s+exclusively\s+for|digitized\s+by|scan(?:ned)?\s+by", re.I)
LETTER_SPACING_RE = re.compile(r"(?:\b[A-Za-z]\s+){3,}[A-Za-z]\b")
COLLAPSED_PAGE_RE = re.compile(r"\bp\s*a\s*g\s*e\s*\d", re.I)
SAFE_FORMAT_CHARACTERS = {"\u200c", "\u200d"}


def is_odd_unicode(character: str) -> bool:
    category = unicodedata.category(character)
    return character == "\ufffd" or category in {"Co", "Cn"} or (
        category == "Cf" and character not in SAFE_FORMAT_CHARACTERS
    )


def issue(
    code: str,
    line_start: int,
    line_end: int,
    severity: str,
    message: str,
    excerpt: str,
) -> dict[str, Any]:
    return {
        "code": code,
        "line_start": line_start,
        "line_end": line_end,
        "severity": severity,
        "message": message,
        "excerpt": excerpt[:240],
    }


def line_starts(text: str) -> list[int]:
    starts = [0]
    for index, character in enumerate(text):
        if character == "\n":
            starts.append(index + 1)
    return starts


def line_for_offset(starts: list[int], offset: int) -> int:
    return bisect_right(starts, offset)


def find_long_sentences(text: str) -> list[dict[str, Any]]:
    findings: list[dict[str, Any]] = []
    starts = line_starts(text)
    for match in SENTENCE_RE.finditer(text):
        sentence = match.group(0)
        compact = " ".join(sentence.split())
        if len(compact) >= LONG_SENTENCE_CHAR_LIMIT:
            findings.append(
                issue(
                    "long_sentence",
                    line_for_offset(starts, match.start()),
                    line_for_offset(starts, max(match.end() - 1, match.start())),
                    "high",
                    "Sentence is at least 500 characters and may fail TTS.",
                    compact,
                )
            )
    return findings


def review_text(text: str, book: str) -> dict[str, Any]:
    lines = text.splitlines()
    issues: list[dict[str, Any]] = []
    normalized_short = [line.strip().casefold() for line in lines if 2 <= len(line.strip()) <= 80]
    repeated_short = {line for line, count in Counter(normalized_short).items() if count >= 2}

    for index, line in enumerate(lines, start=1):
        stripped = line.strip()
        if stripped.isdigit():
            issues.append(
                issue(
                    "likely_page_number",
                    index,
                    index,
                    "medium",
                    "Line contains only digits and may be page furniture.",
                    line,
                )
            )

        if 2 <= len(stripped) <= 80 and stripped.casefold() in repeated_short:
            issues.append(issue(
                "repeated_page_furniture", index, index, "medium",
                "Short line repeats and may be a page header or footer.", line,
            ))

        if WATERMARK_RE.search(line):
            issues.append(issue(
                "watermark", index, index, "high",
                "Line resembles a scan or distribution watermark.", line,
            ))

        if line.rstrip().endswith("-") and index < len(lines):
            issues.append(
                issue(
                    "hyphenated_line_break",
                    index,
                    index + 1,
                    "medium",
                    "Line ends with a hyphen and may split a word across lines.",
                    line + "\n" + lines[index],
                )
            )

        if line.count("|") >= 2 or line.count("\t") >= 2:
            issues.append(
                issue(
                    "table_like_block",
                    index,
                    index,
                    "medium",
                    "Line contains repeated column separators.",
                    line,
                )
            )

        if any(character in line for character in "<>&"):
            issues.append(issue(
                "tts_sensitive_character", index, index, "low",
                "Line contains punctuation that would need escaping in SSML mode.", line,
            ))

        if LETTER_SPACING_RE.search(line) or COLLAPSED_PAGE_RE.search(line) or re.search(r"\S {2,}\S", line):
            issues.append(issue(
                "irregular_spacing", index, index, "medium",
                "Line contains spacing typical of PDF extraction damage.", line,
            ))

        if any(is_odd_unicode(character) for character in line):
            issues.append(issue(
                "odd_unicode", index, index, "high",
                "Line contains replacement, private-use, unassigned, or unsafe formatting characters.", line,
            ))

        visible = [character for character in line if not character.isspace()]
        if len(visible) >= 8:
            prose = sum(character.isalnum() or character in ".,;:!?'-\"()[]{}<>/&=+*_%" for character in visible)
            if prose / len(visible) < 0.55:
                issues.append(issue(
                    "ocr_garbage", index, index, "high",
                    "Line is dominated by symbols and may be OCR garbage.", line,
                ))

        if 0 < len(stripped) <= 20 and index > 1 and index < len(lines):
            before = lines[index - 2].strip()
            after = lines[index].strip()
            if len(before) >= 50 and len(after) >= 50 and not stripped.endswith(('.', ':', '!', '?')):
                issues.append(issue(
                    "orphan_line", index, index, "low",
                    "Short fragment sits between longer prose lines.", line,
                ))

    issues.extend(find_long_sentences(text))

    return {
        "schema_version": 1,
        "book": book,
        "generated_at": utc_now(),
        "input": "text/sanitized.txt",
        "issues": issues,
    }


def review_job(paths: JobPaths, force: bool = False) -> dict[str, Any]:
    if not paths.sanitized_text.exists():
        update_step(paths, "review", "error", error=f"Missing sanitized text: {paths.sanitized_text}")
        raise FileNotFoundError(f"Missing sanitized text: {paths.sanitized_text}")

    if paths.review_report.exists() and not force:
        raise FileExistsError(f"Review report already exists: {paths.review_report}")

    report = review_text(paths.sanitized_text.read_text(encoding="utf-8"), paths.book)
    atomic_write_json(paths.review_report, report)
    update_step(paths, "review", "ok", output="reports/review.json")
    return report
