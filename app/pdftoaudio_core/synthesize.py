from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Callable

from .jobs import JobPaths, atomic_write_json, atomic_write_text, update_step, utc_now
from .tts_validation import blocking_findings, validate_tts_text


DEFAULT_PROVIDER = "google"
DEFAULT_LANGUAGE_CODE = "en-US"
DEFAULT_VOICE = "en-US-Casual-K"

Synthesizer = Callable[[str], bytes]


def atomic_write_bytes(path: Path, content: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_name(f".{path.name}.tmp")
    tmp_path.write_bytes(content)
    tmp_path.replace(path)


def chunk_files(paths: JobPaths) -> list[Path]:
    if not paths.chunks_dir.exists():
        return []
    return sorted(paths.chunks_dir.glob("*.txt"))


def done_marker_path(chunk_path: Path) -> Path:
    return chunk_path.with_name(f"{chunk_path.name}.done")


def audio_path_for_chunk(paths: JobPaths, chunk_path: Path) -> Path:
    return paths.audio_dir / f"{chunk_path.stem}.mp3"


def create_google_synthesizer(
    voice: str = DEFAULT_VOICE,
    language_code: str = DEFAULT_LANGUAGE_CODE,
    credentials: Path | None = None,
) -> Synthesizer:
    if credentials is not None:
        os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = str(credentials.expanduser().resolve())

    try:
        from google.cloud import texttospeech
    except ModuleNotFoundError as exc:
        raise ModuleNotFoundError(
            "google-cloud-texttospeech is required for provider 'google'. "
            "Install project dependencies with: uv sync"
        ) from exc

    client = texttospeech.TextToSpeechClient()
    voice_params = texttospeech.VoiceSelectionParams(
        language_code=language_code,
        name=voice,
    )
    audio_config = texttospeech.AudioConfig(
        audio_encoding=texttospeech.AudioEncoding.MP3,
    )

    def synthesize_text(text: str) -> bytes:
        synthesis_input = texttospeech.SynthesisInput(text=text)
        response = client.synthesize_speech(
            input=synthesis_input,
            voice=voice_params,
            audio_config=audio_config,
        )
        return response.audio_content

    return synthesize_text


def create_synthesizer(
    provider: str,
    voice: str = DEFAULT_VOICE,
    language_code: str = DEFAULT_LANGUAGE_CODE,
    credentials: Path | None = None,
) -> Synthesizer:
    if provider == "google":
        return create_google_synthesizer(
            voice=voice,
            language_code=language_code,
            credentials=credentials,
        )
    raise ValueError("provider must be 'google'")


def synthesize_job(
    paths: JobPaths,
    provider: str = DEFAULT_PROVIDER,
    voice: str = DEFAULT_VOICE,
    language_code: str = DEFAULT_LANGUAGE_CODE,
    credentials: Path | None = None,
    force: bool = False,
    mark_done: bool = True,
    synthesizer: Synthesizer | None = None,
) -> dict[str, Any]:
    chunks = chunk_files(paths)
    if not chunks:
        message = f"No chunk files found: {paths.chunks_dir}"
        update_step(paths, "synthesize", "error", error=message)
        raise FileNotFoundError(message)

    try:
        chunk_metadata: dict[str, dict[str, Any]] | None = None
        if paths.chunk_report.exists():
            chunk_report = json.loads(paths.chunk_report.read_text(encoding="utf-8"))
            chunk_metadata = {
                entry["path"]: entry for entry in chunk_report.get("chunks", [])
                if isinstance(entry, dict) and isinstance(entry.get("path"), str)
            }
            for chunk_path in chunks:
                relative = f"chunks/{chunk_path.name}"
                if relative not in chunk_metadata:
                    raise ValueError(f"Chunk report is missing {chunk_path.name}")

        validation_entries = []
        blocked_chunks = []
        for chunk_path in chunks:
            text = chunk_path.read_text(encoding="utf-8")
            if not text.strip():
                continue
            validation = validate_tts_text(text, f"chunks/{chunk_path.name}")
            validation_entries.append(validation)
            if blocking_findings(validation):
                blocked_chunks.append(chunk_path.name)
        validation_report = {
            "schema_version": 1,
            "book": paths.book,
            "generated_at": utc_now(),
            "chunks": validation_entries,
            "blocked_chunks": blocked_chunks,
        }
        atomic_write_json(paths.tts_validation_report, validation_report)
        if blocked_chunks:
            raise ValueError(
                f"TTS validation failed for {len(blocked_chunks)} chunk(s); "
                f"see {paths.tts_validation_report}"
            )

        synthesize_text = synthesizer or create_synthesizer(
            provider=provider,
            voice=voice,
            language_code=language_code,
            credentials=credentials,
        )

        paths.audio_dir.mkdir(parents=True, exist_ok=True)
        entries: list[dict[str, Any]] = []

        for index, chunk_path in enumerate(chunks, start=1):
            output_path = audio_path_for_chunk(paths, chunk_path)
            marker_path = done_marker_path(chunk_path)
            text = chunk_path.read_text(encoding="utf-8")

            if not text.strip():
                status = "empty"
            elif output_path.exists() and not force:
                status = "skipped"
            else:
                audio = synthesize_text(text)
                atomic_write_bytes(output_path, audio)
                status = "created"

            if mark_done and output_path.exists():
                atomic_write_text(marker_path, f"audio/{output_path.name}\n")

            relative_chunk = f"chunks/{chunk_path.name}"
            entry = {
                "index": index,
                "chunk": relative_chunk,
                "audio": f"audio/{output_path.name}",
                "done_marker": f"chunks/{marker_path.name}" if marker_path.exists() else None,
                "characters": len(text),
                "bytes": len(text.encode("utf-8")),
                "status": status,
            }
            metadata = chunk_metadata.get(relative_chunk) if chunk_metadata is not None else None
            if metadata and metadata.get("chapter_id") is not None:
                entry.update(
                    {
                        "chapter_id": metadata["chapter_id"],
                        "chapter_title": metadata["chapter_title"],
                        "chapter_type": metadata["chapter_type"],
                    }
                )
            entries.append(entry)

        report = {
            "schema_version": 1,
            "book": paths.book,
            "generated_at": utc_now(),
            "input": "chunks/",
            "output": "audio/",
            "provider": provider,
            "voice": voice,
            "language_code": language_code,
            "chunks": entries,
        }
        atomic_write_json(paths.synthesize_report, report)
        update_step(paths, "synthesize", "ok", output="audio/")
        return report
    except Exception as exc:
        update_step(paths, "synthesize", "error", error=str(exc))
        raise
