from __future__ import annotations

import hashlib
import json
import re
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
from .tts_validation import blocking_findings, validate_tts_text


DEFAULT_SECTION_CHARS = 12000
CodexRunner = Callable[[dict[str, Any], Path], dict[str, Any]]
FURNITURE_CODES = {"likely_page_number", "repeated_page_furniture", "watermark"}
INLINE_CODE_RE = re.compile(r"(?<!`)`([^`\n]+)`(?!`)")


def source_digest(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def normalize_spoken_markdown(text: str) -> tuple[str, int]:
    return INLINE_CODE_RE.subn(r"\1", text)


def remediate_spoken_markdown(
    paths: JobPaths,
    apply: bool = False,
    force: bool = False,
) -> dict[str, Any]:
    if apply and not force:
        raise ValueError("--apply requires --force")

    candidates = [paths.cleaned_text]
    if paths.chunks_dir.exists():
        candidates.extend(sorted(paths.chunks_dir.glob("*.txt")))

    entries = []
    unsafe_files = []
    rewrites: list[tuple[Path, str]] = []
    for path in candidates:
        if not path.exists():
            continue
        text = path.read_text(encoding="utf-8")
        normalized, replacements = normalize_spoken_markdown(text)
        remaining = normalized.count("`")
        if remaining:
            unsafe_files.append(str(path.relative_to(paths.job_dir)))
        if replacements or remaining:
            entries.append({
                "path": str(path.relative_to(paths.job_dir)),
                "paired_tokens": replacements,
                "remaining_backticks": remaining,
            })
        if replacements:
            rewrites.append((path, normalized))

    if apply and unsafe_files:
        raise ValueError(
            f"Unsafe Markdown remains in {unsafe_files[0]}; "
            "fix it manually before applying remediation"
        )
    if apply:
        for path, normalized in rewrites:
            atomic_write_text(path, normalized)

    return {
        "book": paths.book,
        "mode": "applied" if apply else "dry-run",
        "files_affected": len(entries),
        "paired_tokens": sum(item["paired_tokens"] for item in entries),
        "unsafe_files": unsafe_files,
        "audio_present": any(paths.audio_dir.glob("*.mp3")) if paths.audio_dir.exists() else False,
        "files": entries,
    }


def _line_for_offset(text: str, offset: int) -> int:
    return text.count("\n", 0, offset) + 1


def _paragraph_blocks(text: str) -> list[tuple[int, int, str]]:
    blocks = []
    for match in re.finditer(r".*?(?:\n\s*\n|\Z)", text, re.S):
        if match.start() == match.end():
            continue
        blocks.append((match.start(), match.end(), match.group(0)))
    return blocks


def plan_sections(
    text: str,
    issues: list[dict[str, Any]],
    max_chars: int = DEFAULT_SECTION_CHARS,
) -> list[dict[str, Any]]:
    if max_chars < 1:
        raise ValueError("max_chars must be positive")
    grouped: list[tuple[int, int, str]] = []
    start = 0
    content = ""
    for block_start, block_end, block in _paragraph_blocks(text):
        if content and len(content) + len(block) > max_chars:
            grouped.append((start, block_start, content))
            start, content = block_start, ""
        if len(block) > max_chars and not content:
            cursor = 0
            while cursor < len(block):
                end = min(cursor + max_chars, len(block))
                grouped.append((block_start + cursor, block_start + end, block[cursor:end]))
                cursor = end
            start = block_end
            continue
        if not content:
            start = block_start
        content += block
    if content:
        grouped.append((start, start + len(content), content))

    sections: list[dict[str, Any]] = []
    for number, (start_offset, end_offset, source_text) in enumerate(grouped, start=1):
        start_line = _line_for_offset(text, start_offset)
        end_line = _line_for_offset(text, max(start_offset, end_offset - 1))
        overlapping = [
            item for item in issues
            if item.get("line_end", item.get("line_start", 0)) >= start_line
            and item.get("line_start", 0) <= end_line
        ]
        sections.append({
            "id": number,
            "source_start_line": start_line,
            "source_end_line": end_line,
            "source_start_offset": start_offset,
            "source_end_offset": end_offset,
            "source_sha256": source_digest(source_text),
            "source_text": source_text,
            "issues": overlapping,
        })
    for index, section in enumerate(sections):
        section["previous_context"] = sections[index - 1]["source_text"][-300:] if index else ""
        section["next_context"] = sections[index + 1]["source_text"][:300] if index + 1 < len(sections) else ""
    return sections


def _change(kind: str, lines: list[int], summary: str, risk: str = "low") -> dict[str, Any]:
    return {"kind": kind, "source_lines": lines, "summary": summary, "risk": risk}


def _looks_like_code(line: str) -> bool:
    stripped = line.strip()
    return line.startswith(("    ", "\t")) or stripped.startswith(("def ", "class ", "if ", "for ", "while ", "{", "}")) or line.count("|") >= 2


def prepare_section(section: dict[str, Any]) -> tuple[str, list[dict[str, Any]]]:
    start_line = section["source_start_line"]
    source = section["source_text"]
    lines = source.splitlines()
    remove_lines: set[int] = set()
    changes: list[dict[str, Any]] = []
    for item in section.get("issues", []):
        if item.get("code") not in FURNITURE_CODES:
            continue
        affected = list(range(item["line_start"], item.get("line_end", item["line_start"]) + 1))
        remove_lines.update(affected)
        changes.append(_change("removed_furniture", affected, f"Removed {item['code'].replace('_', ' ')}."))
    kept = [line for offset, line in enumerate(lines, start=start_line) if offset not in remove_lines]
    prepared = "\n".join(kept)

    def repair(match: re.Match[str]) -> str:
        line = start_line + prepared[:match.start()].count("\n")
        changes.append(_change("repaired_word", [line, line + 1], "Joined a word split across a PDF line break."))
        return match.group(1) + match.group(2)

    prepared = re.sub(r"([A-Za-z]{2,})-\n([a-z]{2,})", repair, prepared)
    output_blocks = []
    for block in re.split(r"\n\s*\n", prepared):
        block_lines = [line.strip() for line in block.splitlines() if line.strip()]
        if not block_lines:
            continue
        if len(block_lines) > 1 and not any(_looks_like_code(line) for line in block.splitlines()):
            first_line = start_line + prepared[:prepared.find(block)].count("\n")
            changes.append(_change(
                "joined_paragraph",
                list(range(first_line, first_line + len(block_lines))),
                "Joined PDF-wrapped prose lines.",
            ))
            output_blocks.append(" ".join(block_lines))
        else:
            output_blocks.append("\n".join(block_lines))
    result = "\n\n".join(output_blocks).strip()
    return (result + "\n" if result else ""), changes


def codex_output_schema() -> dict[str, Any]:
    change = {
        "type": "object",
        "additionalProperties": False,
        "required": ["kind", "source_lines", "summary", "risk"],
        "properties": {
            "kind": {"type": "string"},
            "source_lines": {"type": "array", "items": {"type": "integer"}},
            "summary": {"type": "string"},
            "risk": {"enum": ["low", "medium", "high"]},
        },
    }
    unresolved = {
        "type": "object",
        "additionalProperties": False,
        "required": ["source_lines", "question"],
        "properties": {
            "source_lines": {"type": "array", "items": {"type": "integer"}},
            "question": {"type": "string"},
        },
    }
    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "type": "object",
        "additionalProperties": False,
        "required": ["section_id", "source_sha256", "cleaned_text", "changes", "unresolved"],
        "properties": {
            "section_id": {"type": "integer"},
            "source_sha256": {"type": "string"},
            "cleaned_text": {"type": "string"},
            "changes": {"type": "array", "items": change},
            "unresolved": {"type": "array", "items": unresolved},
        },
    }


def build_codex_prompt(payload: dict[str, Any]) -> str:
    contract = """Clean one audiobook section. Preserve meaning, sequence, chapter structure, examples, and attribution. Do not summarize ordinary prose. Repair extraction artifacts and broken sentences. Remove page furniture and watermarks. Convert source-code listings and dense tables into concise spoken explanations that preserve technical meaning. Retain exact inline tokens when a listener needs them. Return audiobook-ready plain text only: do not use Markdown formatting, backticks, fenced code blocks, or other visual markup. Report uncertainty instead of inventing text. Return only the target section, never continuity excerpts. Record every deletion and code/table conversion."""
    return contract + "\n\nINPUT JSON:\n" + json.dumps(payload, ensure_ascii=False, indent=2)


def run_codex_section(
    payload: dict[str, Any],
    schema_path: Path,
    output_path: Path,
    project_root: Path,
    command: str = "codex",
) -> dict[str, Any]:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    completed = subprocess.run(
        [
            command, "exec", "--ephemeral", "--sandbox", "read-only",
            "--color", "never", "--output-schema", str(schema_path),
            "--output-last-message", str(output_path), "-",
        ],
        input=build_codex_prompt(payload),
        text=True,
        capture_output=True,
        cwd=project_root,
        check=False,
    )
    if completed.returncode != 0:
        raise RuntimeError(completed.stderr.strip() or "codex exec failed")
    return json.loads(output_path.read_text(encoding="utf-8"))


def _output_covers_line(output: dict[str, Any], line: int) -> bool:
    records = output.get("changes", []) + output.get("unresolved", [])
    return any(line in record.get("source_lines", []) for record in records)


def validate_section_output(section: dict[str, Any], prepared: str, output: dict[str, Any]) -> None:
    if output.get("section_id") != section["id"]:
        raise ValueError(f"Cleanup output has wrong section id for section {section['id']}")
    if output.get("source_sha256") != section["source_sha256"]:
        raise ValueError(f"Cleanup output is stale for section {section['id']}")
    cleaned = output.get("cleaned_text", "")
    if not cleaned.strip():
        raise ValueError(f"Cleanup output is empty for section {section['id']}")
    ratio = len(cleaned) / max(1, len(prepared))
    conversions = [item for item in output.get("changes", []) if item.get("kind") in {"spoken_code", "spoken_table"}]
    if ratio < 0.65 and not conversions:
        raise ValueError(f"Cleanup output removed too much text in section {section['id']}")
    if ratio > 1.25:
        raise ValueError(f"Cleanup output added too much text in section {section['id']}")
    for item in section.get("issues", []):
        if item.get("severity") == "high" and not _output_covers_line(output, item["line_start"]):
            raise ValueError(f"High-severity issue is not addressed in section {section['id']}")


def _markdown_report(report: dict[str, Any]) -> str:
    lines = [
        f"# Cleanup report: {report['book']}", "",
        f"- Sections: {report['sections']}",
        f"- Reused: {report['reused_sections']}",
        f"- Input characters: {report['input_characters']}",
        f"- Output characters: {report['output_characters']}",
        f"- Unresolved questions: {len(report['unresolved'])}", "",
        "## Changes", "",
    ]
    for item in report["changes"]:
        lines.append(f"- Section {item['section_id']}: {item['summary']} ({item['risk']})")
    if report["unresolved"]:
        lines.extend(["", "## Unresolved", ""])
        for item in report["unresolved"]:
            lines.append(f"- Section {item['section_id']}: {item['question']}")
    return "\n".join(lines) + "\n"


def clean_job(
    paths: JobPaths,
    mode: str = "codex",
    force: bool = False,
    section_id: int | None = None,
    max_chars: int = DEFAULT_SECTION_CHARS,
    runner: CodexRunner | None = None,
    codex_command: str = "codex",
) -> dict[str, Any]:
    if mode != "codex":
        raise ValueError("mode must be 'codex'")
    if not paths.sanitized_text.exists():
        raise FileNotFoundError(f"Missing sanitized text: {paths.sanitized_text}")
    if not paths.review_report.exists():
        raise FileNotFoundError(f"Missing review report: {paths.review_report}")
    text = paths.sanitized_text.read_text(encoding="utf-8")
    review = json.loads(paths.review_report.read_text(encoding="utf-8"))
    digest = source_digest(text)
    if force and paths.cleanup_dir.exists():
        shutil.rmtree(paths.cleanup_dir)
        paths.cleanup_dir.mkdir(parents=True, exist_ok=True)
    if paths.cleanup_sections.exists():
        old_plan = json.loads(paths.cleanup_sections.read_text(encoding="utf-8"))
        if old_plan.get("source_sha256") != digest:
            raise ValueError("Sanitized text changed; rerun clean with --force")

    sections = plan_sections(text, review.get("issues", []), max_chars=max_chars)
    plan = {
        "schema_version": 1, "book": paths.book, "generated_at": utc_now(),
        "source": "text/sanitized.txt", "source_sha256": digest,
        "max_chars": max_chars,
        "sections": [{key: value for key, value in item.items() if key != "source_text"} for item in sections],
    }
    atomic_write_json(paths.cleanup_sections, plan)
    input_dir = paths.cleanup_dir / "input"
    output_dir = paths.cleanup_dir / "output"
    schema_path = paths.cleanup_dir / "codex-output.schema.json"
    atomic_write_json(schema_path, codex_output_schema())
    selected = sections if section_id is None else [item for item in sections if item["id"] == section_id]
    if not selected:
        raise ValueError(f"Unknown cleanup section: {section_id}")
    reused = 0
    for section in selected:
        prepared, deterministic_changes = prepare_section(section)
        payload = {
            "section_id": section["id"],
            "source_sha256": section["source_sha256"],
            "source_start_line": section["source_start_line"],
            "source_end_line": section["source_end_line"],
            "prepared_text": prepared,
            "previous_context": section["previous_context"],
            "next_context": section["next_context"],
            "issues": section["issues"],
            "deterministic_changes": deterministic_changes,
        }
        input_path = input_dir / f"{section['id']:03d}.json"
        output_path = output_dir / f"{section['id']:03d}.json"
        atomic_write_json(input_path, payload)
        if output_path.exists():
            output = json.loads(output_path.read_text(encoding="utf-8"))
            if output.get("source_sha256") == section["source_sha256"]:
                output["cleaned_text"], replacements = normalize_spoken_markdown(output.get("cleaned_text", ""))
                output["markdown_delimiters_removed"] = (
                    output.get("markdown_delimiters_removed", 0) + replacements
                )
                validate_section_output(section, prepared, output)
                atomic_write_json(output_path, output)
                reused += 1
                continue
        if runner is not None:
            output = runner(payload, schema_path)
        else:
            output = run_codex_section(payload, schema_path, output_path, paths.root, command=codex_command)
        output["cleaned_text"], replacements = normalize_spoken_markdown(output.get("cleaned_text", ""))
        output["markdown_delimiters_removed"] = replacements
        validate_section_output(section, prepared, output)
        atomic_write_json(output_path, output)

    if section_id is not None:
        return {"status": "partial", "sections": len(sections), "processed_section": section_id, "reused_sections": reused}

    outputs = []
    all_changes = []
    unresolved = []
    markdown_delimiters_removed = 0
    for section in sections:
        output_path = output_dir / f"{section['id']:03d}.json"
        if not output_path.exists():
            raise ValueError(f"Missing cleanup output for section {section['id']}")
        output = json.loads(output_path.read_text(encoding="utf-8"))
        output["cleaned_text"], replacements = normalize_spoken_markdown(output.get("cleaned_text", ""))
        markdown_delimiters_removed += output.get("markdown_delimiters_removed", 0) + replacements
        prepared, _ = prepare_section(section)
        validate_section_output(section, prepared, output)
        outputs.append(output["cleaned_text"].strip())
        all_changes.extend({**item, "section_id": section["id"]} for item in output.get("changes", []))
        unresolved.extend({**item, "section_id": section["id"]} for item in output.get("unresolved", []))
    cleaned = "\n\n".join(outputs).strip() + "\n"
    tts_report = validate_tts_text(cleaned, "text/cleaned.txt")
    atomic_write_json(paths.tts_validation_report, {**tts_report, "book": paths.book})
    if blocking_findings(tts_report):
        raise ValueError(f"Cleaned text failed TTS validation; see {paths.tts_validation_report}")
    report = {
        "schema_version": 1, "book": paths.book, "generated_at": utc_now(),
        "status": "ok", "mode": mode, "source_sha256": digest,
        "sections": len(sections), "reused_sections": reused,
        "input_characters": len(text), "output_characters": len(cleaned),
        "markdown_delimiters_removed": markdown_delimiters_removed,
        "changes": all_changes, "unresolved": unresolved,
        "output": "text/cleaned.txt",
    }
    atomic_write_text(paths.cleaned_text, cleaned)
    atomic_write_json(paths.cleanup_report, report)
    atomic_write_text(paths.cleanup_markdown, _markdown_report(report))
    manifest = load_manifest(paths)
    manifest.setdefault("settings", {})["cleanup_mode"] = mode
    save_manifest(paths, manifest)
    update_step(paths, "clean", "ok", output="text/cleaned.txt")
    return report
