import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from app.pdftoaudio_core.finalize import finalize_job
from app.pdftoaudio_core.jobs import init_job, load_manifest, resolve_job


class FinalizeTests(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.project_root = Path(self.tmpdir.name)
        pdf = self.project_root / "book.pdf"
        pdf.write_bytes(b"%PDF")
        init_job(self.project_root, "book", pdf)
        self.paths = resolve_job(self.project_root, "book")
        self.paths.audio_dir.mkdir(parents=True, exist_ok=True)
        (self.paths.audio_dir / "001.mp3").write_bytes(b"ID3-one")
        (self.paths.audio_dir / "002.mp3").write_bytes(b"ID3-two")
        self.paths.synthesize_report.write_text(json.dumps({"chunks": [
            {"status": "created", "audio": "audio/001.mp3"},
            {"status": "created", "audio": "audio/002.mp3"},
        ]}), encoding="utf-8")

    def tearDown(self):
        self.tmpdir.cleanup()

    def fake_runner(self, command):
        if command[0] == "ffmpeg":
            Path(command[-1]).write_bytes(b"ID3-final")
            return subprocess.CompletedProcess(command, 0, "", "")
        return subprocess.CompletedProcess(command, 0, '{"format":{"duration":"3.5","size":"9"}}', "")

    def test_finalize_writes_verified_final_audio_and_report(self):
        report = finalize_job(self.paths, runner=self.fake_runner, create_m4b_output=False)
        self.assertEqual(self.paths.final_audio.read_bytes(), b"ID3-final")
        self.assertEqual(report["segments"], 2)
        self.assertEqual(report["duration_seconds"], 3.5)
        self.assertEqual(load_manifest(self.paths)["steps"]["finalize"]["status"], "ok")

    def test_finalize_rejects_missing_audio(self):
        (self.paths.audio_dir / "002.mp3").unlink()
        with self.assertRaises(FileNotFoundError):
            finalize_job(self.paths, runner=self.fake_runner, create_m4b_output=False)

    def test_finalize_rejects_duplicate_audio(self):
        self.paths.synthesize_report.write_text(json.dumps({"chunks": [
            {"status": "created", "audio": "audio/001.mp3"},
            {"status": "skipped", "audio": "audio/001.mp3"},
        ]}), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            finalize_job(self.paths, runner=self.fake_runner, create_m4b_output=False)

    def test_finalize_refuses_overwrite_without_force(self):
        finalize_job(self.paths, runner=self.fake_runner, create_m4b_output=False)
        with self.assertRaises(FileExistsError):
            finalize_job(self.paths, runner=self.fake_runner, create_m4b_output=False)

    def test_finalize_cleans_temporary_output_after_ffmpeg_failure(self):
        def failed(command):
            return subprocess.CompletedProcess(command, 1, "", "failed")
        with self.assertRaisesRegex(RuntimeError, "failed"):
            finalize_job(self.paths, runner=failed, create_m4b_output=False)
        self.assertFalse((self.paths.audio_dir / ".final.tmp.mp3").exists())

    def test_m4b_failure_preserves_final_mp3(self):
        calls = 0

        def runner(command):
            nonlocal calls
            if command[0] == "ffmpeg":
                calls += 1
                if calls == 1:
                    Path(command[-1]).write_bytes(b"ID3-final")
                    return subprocess.CompletedProcess(command, 0, "", "")
                return subprocess.CompletedProcess(command, 1, "", "m4b failed")
            return subprocess.CompletedProcess(command, 0, '{"format":{"duration":"3.5","size":"9"}}', "")

        with self.assertRaisesRegex(RuntimeError, "m4b failed"):
            finalize_job(self.paths, runner=runner)
        self.assertEqual(self.paths.final_audio.read_bytes(), b"ID3-final")


if __name__ == "__main__":
    unittest.main()
