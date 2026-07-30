import json
import tempfile
import unittest
from pathlib import Path

from app.pdftoaudio_core.jobs import init_job, load_manifest, resolve_job
from app.pdftoaudio_core.synthesize import synthesize_job


class FakeSynthesizer:
    def __init__(self):
        self.calls = []

    def __call__(self, text):
        self.calls.append(text)
        return f"audio:{text}".encode("utf-8")


class SynthesizeTests(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.project_root = Path(self.tmpdir.name)
        self.pdf = self.project_root / "book.pdf"
        self.pdf.write_bytes(b"%PDF-1.4 test fixture")
        init_job(self.project_root, "my-book", self.pdf)
        self.paths = resolve_job(self.project_root, "my-book")

    def tearDown(self):
        self.tmpdir.cleanup()

    def write_chunks(self):
        self.paths.chunks_dir.mkdir(parents=True, exist_ok=True)
        (self.paths.chunks_dir / "001.txt").write_text("One.", encoding="utf-8")
        (self.paths.chunks_dir / "002.txt").write_text("Two.", encoding="utf-8")

    def test_synthesize_job_writes_mp3s_report_markers_and_manifest(self):
        self.write_chunks()
        fake = FakeSynthesizer()

        report = synthesize_job(self.paths, synthesizer=fake)

        self.assertEqual(fake.calls, ["One.", "Two."])
        self.assertEqual((self.paths.audio_dir / "001.mp3").read_bytes(), b"audio:One.")
        self.assertEqual((self.paths.audio_dir / "002.mp3").read_bytes(), b"audio:Two.")
        self.assertEqual((self.paths.chunks_dir / "001.txt.done").read_text(encoding="utf-8"), "audio/001.mp3\n")
        self.assertEqual([entry["status"] for entry in report["chunks"]], ["created", "created"])
        saved = json.loads(self.paths.synthesize_report.read_text(encoding="utf-8"))
        self.assertEqual(saved["provider"], "google")
        manifest = load_manifest(self.paths)
        self.assertEqual(manifest["steps"]["synthesize"]["status"], "ok")

    def test_synthesize_job_skips_existing_audio_without_force(self):
        self.write_chunks()
        self.paths.audio_dir.mkdir(parents=True, exist_ok=True)
        (self.paths.audio_dir / "001.mp3").write_bytes(b"existing")
        fake = FakeSynthesizer()

        report = synthesize_job(self.paths, synthesizer=fake)

        self.assertEqual(fake.calls, ["Two."])
        self.assertEqual((self.paths.audio_dir / "001.mp3").read_bytes(), b"existing")
        self.assertEqual((self.paths.audio_dir / "002.mp3").read_bytes(), b"audio:Two.")
        self.assertEqual([entry["status"] for entry in report["chunks"]], ["skipped", "created"])

    def test_synthesize_job_force_rewrites_existing_audio(self):
        self.write_chunks()
        self.paths.audio_dir.mkdir(parents=True, exist_ok=True)
        (self.paths.audio_dir / "001.mp3").write_bytes(b"existing")
        fake = FakeSynthesizer()

        synthesize_job(self.paths, force=True, synthesizer=fake)

        self.assertEqual(fake.calls, ["One.", "Two."])
        self.assertEqual((self.paths.audio_dir / "001.mp3").read_bytes(), b"audio:One.")

    def test_synthesize_job_can_skip_done_markers(self):
        self.write_chunks()

        synthesize_job(self.paths, mark_done=False, synthesizer=FakeSynthesizer())

        self.assertFalse((self.paths.chunks_dir / "001.txt.done").exists())

    def test_synthesize_job_skips_empty_chunks(self):
        self.paths.chunks_dir.mkdir(parents=True, exist_ok=True)
        (self.paths.chunks_dir / "001.txt").write_text("", encoding="utf-8")
        fake = FakeSynthesizer()

        report = synthesize_job(self.paths, synthesizer=fake)

        self.assertEqual(fake.calls, [])
        self.assertEqual(report["chunks"][0]["status"], "empty")
        self.assertFalse((self.paths.audio_dir / "001.mp3").exists())
        self.assertFalse((self.paths.chunks_dir / "001.txt.done").exists())

    def test_synthesize_job_reports_missing_chunks(self):
        with self.assertRaises(FileNotFoundError) as context:
            synthesize_job(self.paths, synthesizer=FakeSynthesizer())

        self.assertIn("No chunk files found", str(context.exception))
        manifest = load_manifest(self.paths)
        self.assertEqual(manifest["steps"]["synthesize"]["status"], "error")

    def test_synthesize_job_blocks_invalid_text_before_provider_call(self):
        self.paths.chunks_dir.mkdir(parents=True, exist_ok=True)
        (self.paths.chunks_dir / "001.txt").write_text("Bad \ufffd text.", encoding="utf-8")
        fake = FakeSynthesizer()

        with self.assertRaises(ValueError) as context:
            synthesize_job(self.paths, synthesizer=fake)

        self.assertIn("TTS validation failed", str(context.exception))
        self.assertEqual(fake.calls, [])
        saved = json.loads(self.paths.tts_validation_report.read_text(encoding="utf-8"))
        self.assertEqual(saved["blocked_chunks"], ["001.txt"])

    def test_synthesize_job_blocks_backticks_before_provider_call(self):
        self.paths.chunks_dir.mkdir(parents=True, exist_ok=True)
        (self.paths.chunks_dir / "001.txt").write_text(
            "Google must not pronounce `token` as backquote.",
            encoding="utf-8",
        )
        fake = FakeSynthesizer()

        with self.assertRaisesRegex(ValueError, "TTS validation failed"):
            synthesize_job(self.paths, synthesizer=fake)

        self.assertEqual(fake.calls, [])

    def test_synthesize_propagates_chapter_metadata_from_chunk_report(self):
        self.write_chunks()
        self.paths.chunk_report.write_text(
            json.dumps(
                {
                    "chunks": [
                        {"path": "chunks/001.txt", "chapter_id": "001", "chapter_title": "Opening", "chapter_type": "other"},
                        {"path": "chunks/002.txt", "chapter_id": "002", "chapter_title": "Chapter 1", "chapter_type": "chapter"},
                    ]
                }
            ),
            encoding="utf-8",
        )
        report = synthesize_job(self.paths, synthesizer=FakeSynthesizer())
        self.assertEqual(
            [(item["chapter_id"], item["chapter_title"], item["chapter_type"]) for item in report["chunks"]],
            [("001", "Opening", "other"), ("002", "Chapter 1", "chapter")],
        )

    def test_synthesize_rejects_chunk_missing_from_chunk_report(self):
        self.write_chunks()
        self.paths.chunk_report.write_text(
            json.dumps({"chunks": [{"path": "chunks/001.txt", "chapter_id": "001"}]}),
            encoding="utf-8",
        )
        with self.assertRaisesRegex(ValueError, "002.txt"):
            synthesize_job(self.paths, synthesizer=FakeSynthesizer())


if __name__ == "__main__":
    unittest.main()
