from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .chunk import DEFAULT_MAX_BYTES, chunk_job
from .chapters import plan_chapters
from .cleanup import DEFAULT_SECTION_CHARS, clean_job, remediate_spoken_markdown
from .extract import extract_pdf
from .finalize import finalize_job
from .jobs import import_text_job, init_job, inspect_status, resolve_job
from .review import review_job
from .sanitize import sanitize_job
from .synthesize import DEFAULT_LANGUAGE_CODE, DEFAULT_PROVIDER, DEFAULT_VOICE, synthesize_job
from .workspace import inspect_workspace, workspace_ready


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="pdftoaudio",
        description="Turn PDFs or narration-ready text into audiobooks through local job files.",
        epilog=(
            "Workspace:\n"
            "  Put source PDFs in books/, then run: pdftoaudio init my-book books/my-book.pdf\n"
            "  Or import UTF-8 text: pdftoaudio import-text my-book /path/to/narration.txt\n"
            "  Generated job files live under jobs/<book>/ and jobs/ stays gitignored.\n"
            "  Run pdftoaudio workspace --fix to create local folders."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    command_parsers: dict[str, argparse.ArgumentParser] = {}

    init_parser = subparsers.add_parser("init", help="Create a job from a source PDF")
    command_parsers["init"] = init_parser
    init_parser.add_argument("book")
    init_parser.add_argument("pdf")
    init_parser.add_argument("--force", action="store_true")

    import_parser = subparsers.add_parser(
        "import-text",
        help="Create a job from narration-ready UTF-8 text",
        description=(
            "Import a UTF-8 text file into a new book job without PDF extraction, "
            "AI cleanup, or speech synthesis. Existing jobs are never overwritten."
        ),
    )
    command_parsers["import-text"] = import_parser
    import_parser.add_argument("book")
    import_parser.add_argument("text", help="Path to narration-ready UTF-8 text")

    status_parser = subparsers.add_parser("status", help="Show job files and next step")
    command_parsers["status"] = status_parser
    status_parser.add_argument("book")

    extract_parser = subparsers.add_parser("extract", help="Extract PDF text")
    command_parsers["extract"] = extract_parser
    extract_parser.add_argument("book")
    extract_parser.add_argument("--force", action="store_true")

    sanitize_parser = subparsers.add_parser(
        "sanitize",
        help="Normalize safe text characters and write sanitize reports",
    )
    command_parsers["sanitize"] = sanitize_parser
    sanitize_parser.add_argument("book")
    sanitize_parser.add_argument("--force", action="store_true")
    sanitize_parser.add_argument("--report-only", action="store_true")

    review_parser = subparsers.add_parser(
        "review",
        help="Flag suspicious text spans without changing text",
    )
    command_parsers["review"] = review_parser
    review_parser.add_argument("book")
    review_parser.add_argument("--force", action="store_true")

    clean_parser = subparsers.add_parser("clean", help="Repair reviewed text with Codex")
    command_parsers["clean"] = clean_parser
    clean_parser.add_argument("book")
    clean_parser.add_argument("--mode", choices=("codex",), default="codex")
    clean_parser.add_argument("--force", action="store_true")
    clean_parser.add_argument("--section", type=int)
    clean_parser.add_argument("--max-chars", type=int, default=DEFAULT_SECTION_CHARS)
    clean_parser.add_argument("--codex-command", default="codex")

    remediate_parser = subparsers.add_parser(
        "remediate-markdown",
        help="Find or remove paired Markdown backticks from derived TTS text",
    )
    command_parsers["remediate-markdown"] = remediate_parser
    remediate_parser.add_argument("book")
    remediate_parser.add_argument("--apply", action="store_true")
    remediate_parser.add_argument("--force", action="store_true")

    chapters_parser = subparsers.add_parser(
        "chapters", help="Plan editable audiobook chapters from cleaned text"
    )
    command_parsers["chapters"] = chapters_parser
    chapters_parser.add_argument("book")
    chapters_parser.add_argument("--force", action="store_true")
    chapters_parser.add_argument("--exclude-front-matter", action="store_true")

    chunk_parser = subparsers.add_parser("chunk", help="Split cleaned text into TTS-sized chunks")
    command_parsers["chunk"] = chunk_parser
    chunk_parser.add_argument("book")
    chunk_parser.add_argument("--force", action="store_true")
    chunk_parser.add_argument("--source", choices=("cleaned", "sanitized"), default="cleaned")
    chunk_parser.add_argument("--max-bytes", type=int, default=DEFAULT_MAX_BYTES)

    synthesize_parser = subparsers.add_parser(
        "synthesize",
        help="Convert chunk files into MP3 segments",
    )
    command_parsers["synthesize"] = synthesize_parser
    synthesize_parser.add_argument("book")
    synthesize_parser.add_argument("--provider", choices=("google",), default=DEFAULT_PROVIDER)
    synthesize_parser.add_argument("--voice", default=DEFAULT_VOICE)
    synthesize_parser.add_argument("--language-code", default=DEFAULT_LANGUAGE_CODE)
    synthesize_parser.add_argument("--credentials")
    synthesize_parser.add_argument("--force", action="store_true")
    synthesize_parser.add_argument("--no-mark-done", action="store_true")

    for command in ("finalize", "stitch"):
        finalize_parser = subparsers.add_parser(command, help="Create final MP3 and chaptered M4B audio")
        command_parsers[command] = finalize_parser
        finalize_parser.add_argument("book")
        finalize_parser.add_argument("--force", action="store_true")
        finalize_parser.add_argument("--no-m4b", action="store_true")
        finalize_parser.add_argument("--cover")

    workspace_parser = subparsers.add_parser(
        "workspace",
        help="Check or create local workspace directories",
        description="Check project folders for source PDFs and generated jobs. Keep credentials under $HOME/.keys.",
        epilog=(
            "PDF workflow:\n"
            "  1. Run: pdftoaudio workspace --fix\n"
            "  2. Put source PDFs in books/\n"
            "  3. Run: pdftoaudio init my-book books/my-book.pdf\n\n"
            "Generated files live under jobs/<book>/ and jobs/ should remain gitignored."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    command_parsers["workspace"] = workspace_parser
    workspace_parser.add_argument("--fix", action="store_true")

    help_parser = subparsers.add_parser("help", help="Show CLI help or command help")
    command_parsers["help"] = help_parser
    help_parser.add_argument("topic", nargs="?")
    parser.set_defaults(command_parsers=command_parsers)

    return parser


def print_status(project_root: Path, book: str) -> int:
    paths = resolve_job(project_root, book)
    if not paths.manifest_path.exists():
        print(f"Missing job manifest: {paths.manifest_path}", file=sys.stderr)
        return 1

    status = inspect_status(paths)
    print(book)
    for display_path, state in status["files"].items():
        print(f"  {display_path:<24} {state}")

    if status["next_command"]:
        print()
        print(f"next: {status['next_command']}")
    else:
        print()
        print("next: job foundation steps complete")
    return 0


def print_workspace(project_root: Path, fix: bool) -> int:
    entries = inspect_workspace(project_root, fix=fix)
    for entry in entries:
        print(f"{entry['path']:<10} {entry['status']:<13} {entry['purpose']}")

    print()
    if workspace_ready(entries):
        print("put PDFs in books/, then run: pdftoaudio init my-book books/my-book.pdf")
        return 0

    print("run: pdftoaudio workspace --fix")
    return 1


def main(argv: list[str] | None = None, project_root: Path | None = None) -> int:
    parser = build_parser()
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        return int(exc.code)

    root = project_root or Path.cwd()

    try:
        if args.command == "help":
            if args.topic is None:
                parser.print_help()
                return 0

            command_parser = args.command_parsers.get(args.topic)
            if command_parser is None:
                print(f"Unknown help topic: {args.topic}", file=sys.stderr)
                return 2

            command_parser.print_help()
            return 0

        if args.command == "init":
            init_job(root, args.book, Path(args.pdf), force=args.force)
            print(f"Initialized job: {args.book}")
            print(f"next: pdftoaudio extract {args.book}")
            return 0

        if args.command == "import-text":
            import_text_job(root, args.book, Path(args.text))
            print(f"Imported text: jobs/{args.book}/text/cleaned.txt")
            print(f"Original preserved: jobs/{args.book}/source/original.txt")
            print(f"next: pdftoaudio chapters {args.book}")
            return 0

        if args.command == "status":
            return print_status(root, args.book)

        if args.command == "extract":
            paths = resolve_job(root, args.book)
            extract_pdf(paths, force=args.force)
            print(f"Extracted raw text: jobs/{args.book}/text/raw.txt")
            print(f"next: pdftoaudio sanitize {args.book}")
            return 0

        if args.command == "sanitize":
            paths = resolve_job(root, args.book)
            sanitize_job(paths, force=args.force, report_only=args.report_only)
            print(f"Wrote sanitize report: jobs/{args.book}/reports/sanitize.json")
            if args.report_only:
                print(f"next: pdftoaudio sanitize {args.book}")
            else:
                print(f"next: pdftoaudio review {args.book}")
            return 0

        if args.command == "review":
            paths = resolve_job(root, args.book)
            report = review_job(paths, force=args.force)
            print(f"Wrote review report: jobs/{args.book}/reports/review.json")
            print(f"issues: {len(report['issues'])}")
            print(f"next: pdftoaudio clean {args.book} --mode codex")
            return 0

        if args.command == "clean":
            paths = resolve_job(root, args.book)
            report = clean_job(
                paths, mode=args.mode, force=args.force, section_id=args.section,
                max_chars=args.max_chars, codex_command=args.codex_command,
            )
            if report["status"] == "partial":
                print(f"Cleaned section: {report['processed_section']}")
                print(f"sections: {report['sections']}")
                return 0
            print(f"Wrote cleaned text: jobs/{args.book}/text/cleaned.txt")
            print(f"sections: {report['sections']}")
            print(f"reused: {report['reused_sections']}")
            print(f"unresolved: {len(report['unresolved'])}")
            print(f"report: jobs/{args.book}/reports/cleanup.json")
            print(f"next: pdftoaudio chapters {args.book}")
            return 0

        if args.command == "remediate-markdown":
            paths = resolve_job(root, args.book)
            report = remediate_spoken_markdown(
                paths,
                apply=args.apply,
                force=args.force,
            )
            print(f"mode: {report['mode']}")
            print(f"files affected: {report['files_affected']}")
            print(f"paired tokens: {report['paired_tokens']}")
            if report["unsafe_files"]:
                print(f"unsafe files: {len(report['unsafe_files'])}")
            if report["mode"] == "applied" and report["audio_present"]:
                print("Existing audio was preserved; resynthesize affected audio explicitly.")
            elif report["mode"] == "dry-run" and report["files_affected"]:
                print(f"next: pdftoaudio remediate-markdown {args.book} --apply --force")
            return 0

        if args.command == "chapters":
            paths = resolve_job(root, args.book)
            report = plan_chapters(
                paths,
                force=args.force,
                exclude_front_matter=args.exclude_front_matter,
            )
            print(f"Wrote chapter plan: jobs/{args.book}/chapters.json")
            print(f"chapters: {report['chapters']}")
            print(f"included: {report['included']}")
            print(f"excluded: {report['excluded']}")
            print(f"next: pdftoaudio chunk {args.book}")
            return 0

        if args.command == "chunk":
            paths = resolve_job(root, args.book)
            report = chunk_job(
                paths,
                source=args.source,
                max_bytes=args.max_bytes,
                force=args.force,
            )
            print(f"Wrote chunks: jobs/{args.book}/chunks/")
            print(f"chunks: {len(report['chunks'])}")
            print(f"next: pdftoaudio synthesize {args.book} --provider google")
            return 0

        if args.command == "synthesize":
            paths = resolve_job(root, args.book)
            report = synthesize_job(
                paths,
                provider=args.provider,
                voice=args.voice,
                language_code=args.language_code,
                credentials=Path(args.credentials) if args.credentials else None,
                force=args.force,
                mark_done=not args.no_mark_done,
            )
            created = sum(1 for chunk in report["chunks"] if chunk["status"] == "created")
            skipped = sum(1 for chunk in report["chunks"] if chunk["status"] == "skipped")
            print(f"Wrote audio: jobs/{args.book}/audio/")
            print(f"created: {created}")
            print(f"skipped: {skipped}")
            print(f"report: jobs/{args.book}/reports/synthesize.json")
            print(f"next: pdftoaudio finalize {args.book}")
            return 0

        if args.command in {"finalize", "stitch"}:
            paths = resolve_job(root, args.book)
            report = finalize_job(
                paths,
                force=args.force,
                create_m4b_output=not args.no_m4b,
                cover=Path(args.cover) if args.cover else None,
            )
            print(f"Wrote final audio: jobs/{args.book}/audio/final.mp3")
            if report.get("outputs", {}).get("m4b"):
                print(f"Wrote chaptered audiobook: jobs/{args.book}/audio/final.m4b")
            print(f"segments: {report['segments']}")
            print(f"duration: {report['duration_seconds']:.2f} seconds")
            print(f"report: jobs/{args.book}/reports/finalize.json")
            print("next: audiobook complete")
            return 0

        if args.command == "workspace":
            return print_workspace(root, fix=args.fix)

        parser.error(f"Command not wired yet: {args.command}")
        return 2

    except (FileNotFoundError, FileExistsError, ModuleNotFoundError, RuntimeError, ValueError) as exc:
        print(str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
