import io
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from app.pdftoaudio_core.cli import main


class CliTests(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.project_root = Path(self.tmpdir.name)
        self.pdf = self.project_root / "book.pdf"
        self.pdf.write_bytes(b"%PDF-1.4 test fixture")

    def tearDown(self):
        self.tmpdir.cleanup()

    def run_cli(self, args):
        stdout = io.StringIO()
        stderr = io.StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            code = main(args, project_root=self.project_root)
        return code, stdout.getvalue(), stderr.getvalue()

    def test_help_lists_commands(self):
        code, stdout, stderr = self.run_cli(["--help"])

        self.assertEqual(code, 0)
        self.assertIn("init", stdout)
        self.assertIn("status", stdout)
        self.assertIn("chunk", stdout)
        self.assertIn("chapters", stdout)
        self.assertIn("synthesize", stdout)
        self.assertIn("workspace", stdout)
        self.assertIn("help", stdout)
        self.assertIn("Put source PDFs in books/", stdout)
        self.assertIn("jobs/ stays gitignored", stdout)
        self.assertEqual(stderr, "")

    def test_help_command_lists_commands(self):
        code, stdout, stderr = self.run_cli(["help"])

        self.assertEqual(code, 0)
        self.assertIn("init", stdout)
        self.assertIn("status", stdout)
        self.assertIn("chunk", stdout)
        self.assertIn("chapters", stdout)
        self.assertIn("synthesize", stdout)
        self.assertIn("workspace", stdout)
        self.assertIn("help", stdout)
        self.assertIn("Put source PDFs in books/", stdout)
        self.assertEqual(stderr, "")

    def test_help_command_prints_command_help(self):
        code, stdout, stderr = self.run_cli(["help", "chunk"])

        self.assertEqual(code, 0)
        self.assertIn("usage: pdftoaudio chunk", stdout)
        self.assertIn("--max-bytes", stdout)
        self.assertEqual(stderr, "")

    def test_help_command_prints_synthesize_help(self):
        code, stdout, stderr = self.run_cli(["help", "synthesize"])

        self.assertEqual(code, 0)
        self.assertIn("usage: pdftoaudio synthesize", stdout)
        self.assertIn("--provider", stdout)
        self.assertIn("--voice", stdout)
        self.assertIn("--credentials", stdout)
        self.assertEqual(stderr, "")

    def test_help_command_prints_clean_help(self):
        code, stdout, stderr = self.run_cli(["help", "clean"])
        self.assertEqual(code, 0)
        self.assertIn("--section", stdout)
        self.assertIn("--codex-command", stdout)
        self.assertEqual(stderr, "")

    def test_help_command_prints_remediate_markdown_help(self):
        code, stdout, stderr = self.run_cli(["help", "remediate-markdown"])

        self.assertEqual(code, 0)
        self.assertIn("--apply", stdout)
        self.assertIn("--force", stdout)
        self.assertEqual(stderr, "")

    def test_help_command_prints_chapters_help(self):
        code, stdout, stderr = self.run_cli(["help", "chapters"])
        self.assertEqual(code, 0)
        self.assertIn("--exclude-front-matter", stdout)
        self.assertIn("--force", stdout)
        self.assertEqual(stderr, "")

    def test_help_command_prints_finalize_and_stitch_help(self):
        for command in ("finalize", "stitch"):
            code, stdout, stderr = self.run_cli(["help", command])
            self.assertEqual(code, 0)
            self.assertIn("--force", stdout)
            self.assertIn("--no-m4b", stdout)
            self.assertIn("--cover", stdout)
            self.assertEqual(stderr, "")

    @patch("app.pdftoaudio_core.cli.finalize_job")
    def test_finalize_prints_summary(self, fake_finalize):
        fake_finalize.return_value = {
            "segments": 2,
            "duration_seconds": 3.5,
            "outputs": {"m4b": {"path": "audio/final.m4b"}},
        }
        code, stdout, stderr = self.run_cli(["finalize", "my-book", "--cover", "~/cover.jpg"])
        self.assertEqual(code, 0)
        self.assertIn("audio/final.mp3", stdout)
        self.assertIn("segments: 2", stdout)
        self.assertIn("audio/final.m4b", stdout)
        self.assertEqual(stderr, "")
        _, kwargs = fake_finalize.call_args
        self.assertEqual(kwargs["cover"], Path("~/cover.jpg"))
        self.assertTrue(kwargs["create_m4b_output"])

    @patch("app.pdftoaudio_core.cli.plan_chapters")
    def test_chapters_prints_summary(self, fake_plan):
        fake_plan.return_value = {"chapters": 4, "included": 3, "excluded": 1}
        code, stdout, stderr = self.run_cli(
            ["chapters", "my-book", "--exclude-front-matter", "--force"]
        )
        self.assertEqual(code, 0)
        self.assertIn("chapters: 4", stdout)
        self.assertIn("included: 3", stdout)
        self.assertIn("excluded: 1", stdout)
        self.assertIn("next: pdftoaudio chunk my-book", stdout)
        fake_plan.assert_called_once()
        _, kwargs = fake_plan.call_args
        self.assertTrue(kwargs["exclude_front_matter"])
        self.assertTrue(kwargs["force"])
        self.assertEqual(stderr, "")

    def test_help_command_rejects_unknown_topic(self):
        code, stdout, stderr = self.run_cli(["help", "missing"])

        self.assertEqual(code, 2)
        self.assertEqual(stdout, "")
        self.assertIn("Unknown help topic: missing", stderr)

    def test_help_command_prints_workspace_help(self):
        code, stdout, stderr = self.run_cli(["help", "workspace"])

        self.assertEqual(code, 0)
        self.assertIn("Put source PDFs in books/", stdout)
        self.assertIn("pdftoaudio init my-book books/my-book.pdf", stdout)
        self.assertIn("jobs/<book>/", stdout)
        self.assertEqual(stderr, "")

    def test_workspace_reports_missing_directories(self):
        code, stdout, stderr = self.run_cli(["workspace"])

        self.assertEqual(code, 1)
        self.assertIn("books/     missing", stdout)
        self.assertIn("jobs/      missing", stdout)
        self.assertNotIn("secrets/", stdout)
        self.assertIn("run: pdftoaudio workspace --fix", stdout)
        self.assertEqual(stderr, "")

    def test_workspace_fix_creates_directories(self):
        code, stdout, stderr = self.run_cli(["workspace", "--fix"])

        self.assertEqual(code, 0)
        self.assertIn("books/     created", stdout)
        self.assertIn("jobs/      created", stdout)
        self.assertNotIn("secrets/", stdout)
        self.assertIn("put PDFs in books/", stdout)
        self.assertTrue((self.project_root / "books").is_dir())
        self.assertTrue((self.project_root / "jobs").is_dir())
        self.assertFalse((self.project_root / "secrets").exists())
        self.assertEqual(stderr, "")

    def test_init_creates_job(self):
        code, stdout, stderr = self.run_cli(["init", "my-book", str(self.pdf)])

        self.assertEqual(code, 0)
        self.assertIn("Initialized job: my-book", stdout)
        self.assertIn("next: pdftoaudio extract my-book", stdout)
        self.assertEqual(stderr, "")
        self.assertTrue((self.project_root / "jobs/my-book/source/original.pdf").exists())

    def test_status_prints_files_and_next_command(self):
        self.run_cli(["init", "my-book", str(self.pdf)])

        code, stdout, stderr = self.run_cli(["status", "my-book"])

        self.assertEqual(code, 0)
        self.assertIn("my-book", stdout)
        self.assertIn("source/original.pdf      ok", stdout)
        self.assertIn("text/raw.txt             missing", stdout)
        self.assertIn("next: pdftoaudio extract my-book", stdout)
        self.assertEqual(stderr, "")

    def test_status_for_missing_job_returns_error(self):
        code, stdout, stderr = self.run_cli(["status", "missing-book"])

        self.assertEqual(code, 1)
        self.assertEqual(stdout, "")
        self.assertIn("Missing job manifest", stderr)

    def test_extract_missing_source_reports_error(self):
        self.run_cli(["init", "my-book", str(self.pdf)])
        source = self.project_root / "jobs/my-book/source/original.pdf"
        source.unlink()

        code, stdout, stderr = self.run_cli(["extract", "my-book"])

        self.assertEqual(code, 1)
        self.assertEqual(stdout, "")
        self.assertIn("Missing source PDF", stderr)

    def test_sanitize_missing_raw_text_reports_error(self):
        self.run_cli(["init", "my-book", str(self.pdf)])

        code, stdout, stderr = self.run_cli(["sanitize", "my-book"])

        self.assertEqual(code, 1)
        self.assertEqual(stdout, "")
        self.assertIn("Missing raw text", stderr)

    def test_review_missing_sanitized_text_reports_error(self):
        self.run_cli(["init", "my-book", str(self.pdf)])

        code, stdout, stderr = self.run_cli(["review", "my-book"])

        self.assertEqual(code, 1)
        self.assertEqual(stdout, "")
        self.assertIn("Missing sanitized text", stderr)

    def test_chunk_missing_cleaned_text_reports_error(self):
        self.run_cli(["init", "my-book", str(self.pdf)])

        code, stdout, stderr = self.run_cli(["chunk", "my-book"])

        self.assertEqual(code, 1)
        self.assertEqual(stdout, "")
        self.assertIn("Missing cleaned text", stderr)

    def test_remediate_markdown_dry_run_does_not_rewrite_files(self):
        self.run_cli(["init", "my-book", str(self.pdf)])
        cleaned = self.project_root / "jobs/my-book/text/cleaned.txt"
        chunk = self.project_root / "jobs/my-book/chunks/001.txt"
        cleaned.write_text("Call `print()`.\n", encoding="utf-8")
        chunk.write_text("Call `print()`.\n", encoding="utf-8")

        code, stdout, stderr = self.run_cli(["remediate-markdown", "my-book"])

        self.assertEqual(code, 0)
        self.assertIn("mode: dry-run", stdout)
        self.assertIn("files affected: 2", stdout)
        self.assertEqual(cleaned.read_text(encoding="utf-8"), "Call `print()`.\n")
        self.assertEqual(chunk.read_text(encoding="utf-8"), "Call `print()`.\n")
        self.assertEqual(stderr, "")

    def test_remediate_markdown_requires_force_to_apply(self):
        self.run_cli(["init", "my-book", str(self.pdf)])
        cleaned = self.project_root / "jobs/my-book/text/cleaned.txt"
        cleaned.write_text("Call `print()`.\n", encoding="utf-8")

        code, stdout, stderr = self.run_cli(
            ["remediate-markdown", "my-book", "--apply"]
        )

        self.assertEqual(code, 1)
        self.assertEqual(stdout, "")
        self.assertIn("--apply requires --force", stderr)
        self.assertEqual(cleaned.read_text(encoding="utf-8"), "Call `print()`.\n")

    def test_remediate_markdown_apply_rewrites_text_not_audio(self):
        self.run_cli(["init", "my-book", str(self.pdf)])
        cleaned = self.project_root / "jobs/my-book/text/cleaned.txt"
        chunk = self.project_root / "jobs/my-book/chunks/001.txt"
        audio = self.project_root / "jobs/my-book/audio/001.mp3"
        cleaned.write_text("Call `print()`.\n", encoding="utf-8")
        chunk.write_text("Call `print()`.\n", encoding="utf-8")
        audio.write_bytes(b"existing audio")

        code, stdout, stderr = self.run_cli(
            ["remediate-markdown", "my-book", "--apply", "--force"]
        )

        self.assertEqual(code, 0)
        self.assertIn("mode: applied", stdout)
        self.assertIn("resynthesize affected audio", stdout)
        self.assertEqual(cleaned.read_text(encoding="utf-8"), "Call print().\n")
        self.assertEqual(chunk.read_text(encoding="utf-8"), "Call print().\n")
        self.assertEqual(audio.read_bytes(), b"existing audio")
        self.assertEqual(stderr, "")

    def test_remediate_markdown_preflights_all_files_before_rewriting(self):
        self.run_cli(["init", "my-book", str(self.pdf)])
        cleaned = self.project_root / "jobs/my-book/text/cleaned.txt"
        chunk = self.project_root / "jobs/my-book/chunks/001.txt"
        cleaned.write_text("Call `print()`.\n", encoding="utf-8")
        chunk.write_text("Broken `token.\n", encoding="utf-8")

        code, stdout, stderr = self.run_cli(
            ["remediate-markdown", "my-book", "--apply", "--force"]
        )

        self.assertEqual(code, 1)
        self.assertEqual(stdout, "")
        self.assertIn("Unsafe Markdown remains", stderr)
        self.assertEqual(cleaned.read_text(encoding="utf-8"), "Call `print()`.\n")
        self.assertEqual(chunk.read_text(encoding="utf-8"), "Broken `token.\n")

    def test_synthesize_missing_chunks_reports_error(self):
        self.run_cli(["init", "my-book", str(self.pdf)])

        code, stdout, stderr = self.run_cli(["synthesize", "my-book"])

        self.assertEqual(code, 1)
        self.assertEqual(stdout, "")
        self.assertIn("No chunk files found", stderr)

    @patch("app.pdftoaudio_core.cli.synthesize_job")
    def test_synthesize_prints_summary(self, fake_synthesize):
        fake_synthesize.return_value = {
            "chunks": [
                {"status": "created"},
                {"status": "skipped"},
            ]
        }

        code, stdout, stderr = self.run_cli(
            [
                "synthesize",
                "my-book",
                "--provider",
                "google",
                "--voice",
                "en-US-Test",
                "--language-code",
                "en-US",
                "--credentials",
                "~/.keys/googletexttospeech/gen-lang-client.json",
                "--force",
                "--no-mark-done",
            ]
        )

        self.assertEqual(code, 0)
        self.assertIn("Wrote audio: jobs/my-book/audio/", stdout)
        self.assertIn("created: 1", stdout)
        self.assertIn("skipped: 1", stdout)
        self.assertEqual(stderr, "")
        _, kwargs = fake_synthesize.call_args
        self.assertEqual(kwargs["provider"], "google")
        self.assertEqual(kwargs["voice"], "en-US-Test")
        self.assertEqual(kwargs["language_code"], "en-US")
        self.assertEqual(
            kwargs["credentials"],
            Path("~/.keys/googletexttospeech/gen-lang-client.json"),
        )
        self.assertTrue(kwargs["force"])
        self.assertFalse(kwargs["mark_done"])


if __name__ == "__main__":
    unittest.main()
