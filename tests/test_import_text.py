import io
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from app.pdftoaudio_core.cli import main
from app.pdftoaudio_core.jobs import inspect_status, load_manifest, resolve_job


class ImportTextTests(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.root = Path(self.tmpdir.name)
        self.source = self.root / "narration.txt"
        self.source.write_text("Chapter 1\n\nHello, world. This is a book.\n", encoding="utf-8")
        self.paths = resolve_job(self.root, "text-book")

    def tearDown(self):
        self.tmpdir.cleanup()

    def run_cli(self, *args):
        stdout, stderr = io.StringIO(), io.StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            code = main(list(args), project_root=self.root)
        return code, stdout.getvalue(), stderr.getvalue()

    def import_text(self):
        result = self.run_cli("import-text", "text-book", str(self.source))
        self.assertEqual(result[0], 0, result[2])
        return result

    def test_import_preserves_original_bytes_and_prepares_cleaned_text(self):
        original = b"\xef\xbb\xbfChapter 1\r\n\r\nCaf\xc3\xa9 by the sea.\r\n"
        self.source.write_bytes(original)
        _, stdout, stderr = self.import_text()
        self.assertEqual((self.paths.source_dir / "original.txt").read_bytes(), original)
        self.assertEqual(self.paths.cleaned_text.read_text(), "Chapter 1\n\nCafé by the sea.\n")
        self.assertFalse(self.paths.source_pdf.exists())
        manifest = load_manifest(self.paths)
        self.assertEqual(manifest["source_kind"], "text")
        self.assertEqual(manifest["source_text"], "source/original.txt")
        self.assertIsNone(manifest["source_pdf"])
        self.assertEqual(manifest["steps"]["import-text"]["status"], "ok")
        self.assertIn("next: pdftoaudio chapters text-book", stdout)
        self.assertEqual(stderr, "")

    def test_import_help_describes_utf8_and_no_synthesis(self):
        code, stdout, stderr = self.run_cli("help", "import-text")
        self.assertEqual(code, 0)
        self.assertIn("UTF-8", stdout)
        self.assertIn("synthesis", stdout)
        self.assertEqual(stderr, "")

    def test_status_skips_pdf_steps_and_reports_text_source(self):
        self.import_text()
        status = inspect_status(self.paths)
        self.assertEqual(status["next_command"], "pdftoaudio chapters text-book")
        self.assertEqual(status["files"]["source/original.txt"], "ok")
        self.assertNotIn("source/original.pdf", status["files"])
        self.assertNotIn("text/raw.txt", status["files"])

    def test_import_progresses_through_chapters_chunks_and_synthesis(self):
        with patch("app.pdftoaudio_core.synthesize.create_synthesizer") as create:
            create.return_value = lambda text: b"fixture audio"
            self.import_text()
            create.assert_not_called()
            for command, expected_next in (
                ("chapters", "pdftoaudio chunk text-book"),
                ("chunk", "pdftoaudio synthesize text-book --provider google"),
                ("synthesize", "pdftoaudio finalize text-book"),
            ):
                code, _, stderr = self.run_cli(command, "text-book")
                self.assertEqual(code, 0, stderr)
                self.assertEqual(inspect_status(self.paths)["next_command"], expected_next)
            self.assertEqual((self.paths.audio_dir / "001.mp3").read_bytes(), b"fixture audio")
            self.paths.final_audio.write_bytes(b"fixture final audio")
            self.paths.final_m4b.write_bytes(b"fixture m4b")
            self.paths.finalize_report.write_text("{}")
            self.assertIsNone(inspect_status(self.paths)["next_command"])

    def test_import_rejects_bad_input_before_creating_job(self):
        for content, message in ((b" \n\t", "empty"), (b"\xff\xfe", "UTF-8")):
            with self.subTest(content=content):
                self.source.write_bytes(content)
                code, _, stderr = self.run_cli("import-text", "text-book", str(self.source))
                self.assertEqual(code, 1)
                self.assertIn(message, stderr)
                self.assertFalse(self.paths.job_dir.exists())

    def test_import_rejects_missing_or_directory_input(self):
        for source in (self.root / "missing.txt", self.root):
            with self.subTest(source=source):
                code, _, stderr = self.run_cli("import-text", "text-book", str(source))
                self.assertEqual(code, 1)
                self.assertIn("text file", stderr)
                self.assertFalse(self.paths.job_dir.exists())

    def test_import_rejects_invalid_book_name(self):
        code, _, _ = self.run_cli("import-text", "../escape", str(self.source))
        self.assertEqual(code, 1)
        self.assertFalse((self.root / "escape").exists())

    def test_import_refuses_existing_job_and_preserves_artifacts(self):
        self.import_text()
        manifest_bytes = self.paths.manifest_path.read_bytes()
        self.paths.final_audio.write_bytes(b"existing audiobook")
        self.source.write_text("Replacement prose.")
        code, _, stderr = self.run_cli("import-text", "text-book", str(self.source))
        self.assertEqual(code, 1)
        self.assertIn("already exists", stderr)
        self.assertEqual(self.paths.manifest_path.read_bytes(), manifest_bytes)
        self.assertEqual(self.paths.final_audio.read_bytes(), b"existing audiobook")
        self.assertNotEqual(self.paths.cleaned_text.read_text(), "Replacement prose.")

    def test_import_refuses_existing_pdf_job(self):
        pdf = self.root / "book.pdf"
        pdf.write_bytes(b"%PDF fixture")
        self.assertEqual(self.run_cli("init", "text-book", str(pdf))[0], 0)
        original_manifest = self.paths.manifest_path.read_bytes()
        self.assertEqual(self.run_cli("import-text", "text-book", str(self.source))[0], 1)
        self.assertEqual(self.paths.manifest_path.read_bytes(), original_manifest)
        self.assertFalse(self.paths.cleaned_text.exists())

    def test_pdf_init_cannot_replace_text_job_even_with_force(self):
        self.import_text()
        pdf = self.root / "book.pdf"
        pdf.write_bytes(b"%PDF fixture")
        manifest_bytes = self.paths.manifest_path.read_bytes()
        for flags in ((), ("--force",)):
            code, _, stderr = self.run_cli("init", "text-book", str(pdf), *flags)
            self.assertEqual(code, 1)
            self.assertIn("imported text", stderr)
            self.assertFalse(self.paths.source_pdf.exists())
            self.assertEqual(self.paths.manifest_path.read_bytes(), manifest_bytes)

    def test_status_reports_missing_imported_text_without_suggesting_pdf_steps(self):
        self.import_text()
        self.paths.cleaned_text.unlink()
        code, _, stderr = self.run_cli("status", "text-book")
        self.assertEqual(code, 1)
        self.assertIn("Missing imported text", stderr)
        self.assertIn("without a BOM", stderr)


if __name__ == "__main__":
    unittest.main()
