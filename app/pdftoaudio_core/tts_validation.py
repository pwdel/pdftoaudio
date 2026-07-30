from __future__ import annotations

import re
import unicodedata
from typing import Any

from .jobs import utc_now


SENTENCE_RE = re.compile(r"[^.!?]+(?:[.!?]+|$)", re.MULTILINE)
LONG_SENTENCE_CHAR_LIMIT = 500


def finding(code: str, line: int, message: str, excerpt: str) -> dict[str, Any]:
    return {"code": code, "line": line, "message": message, "excerpt": excerpt[:240]}


def validate_tts_text(text: str, source: str) -> dict[str, Any]:
    warnings: list[dict[str, Any]] = []
    blocking: list[dict[str, Any]] = []
    if not text.strip():
        blocking.append(finding("empty_text", 1, "Text is empty.", ""))

    for line_number, line in enumerate(text.splitlines() or [""], start=1):
        if any(character in line for character in "<>&"):
            warnings.append(finding(
                "tts_sensitive_character", line_number,
                "Text contains punctuation that would need escaping in SSML mode.", line,
            ))
        if any(ord(character) < 32 and character not in "\n\t" for character in line):
            blocking.append(finding("unsafe_control", line_number, "Text contains an unsafe control character.", line))
        if "\ufffd" in line:
            blocking.append(finding("replacement_character", line_number, "Text contains a Unicode replacement character.", line))
        if any(unicodedata.category(character) == "Co" for character in line):
            blocking.append(finding("private_use_character", line_number, "Text contains a private-use character.", line))
        if "`" in line:
            blocking.append(finding(
                "markdown_backtick",
                line_number,
                "Text contains a Markdown backtick that may be spoken aloud.",
                line,
            ))

    for match in SENTENCE_RE.finditer(text):
        compact = " ".join(match.group(0).split())
        if len(compact) >= LONG_SENTENCE_CHAR_LIMIT:
            line_number = text.count("\n", 0, match.start()) + 1
            blocking.append(finding("long_sentence", line_number, "Sentence is at least 500 characters.", compact))

    return {
        "schema_version": 1,
        "generated_at": utc_now(),
        "source": source,
        "characters": len(text),
        "bytes": len(text.encode("utf-8")),
        "warnings": warnings,
        "blocking": blocking,
    }


def blocking_findings(report: dict[str, Any]) -> list[dict[str, Any]]:
    return list(report.get("blocking", []))
