import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from app.pdftoaudio_core.jobs import init_job, resolve_job
from app.pdftoaudio_core.m4b import (
    build_timed_chapters,
    create_m4b,
    render_ffmetadata,
)


class M4bTests(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.root = Path(self.tmpdir.name)
        pdf = self.root / "book.pdf"
        pdf.write_bytes(b"%PDF")
        init_job(self.root, "book", pdf)
        self.paths = resolve_job(self.root, "book")
        self.paths.audio_dir.mkdir(parents=True, exist_ok=True)
        self.audio = [self.paths.audio_dir / name for name in ("001.mp3", "002.mp3", "003.mp3")]
        for path in self.audio:
            path.write_bytes(b"ID3")
        self.entries = [
            {"chapter_id": "001", "chapter_title": "Opening", "chapter_type": "other"},
            {"chapter_id": "001", "chapter_title": "Opening", "chapter_type": "other"},
            {"chapter_id": "002", "chapter_title": "Chapter 1", "chapter_type": "chapter"},
        ]
        self.paths.book_metadata.write_text(json.dumps({
            "schema_version": 1,
            "title": "A=B; C#D",
            "authors": ["One", "Two"],
            "narrator": "Narrator",
            "description": "Line one\nLine two",
            "language": "en-US",
            "genre": "Audiobook",
            "cover": None,
        }), encoding="utf-8")
        self.paths.finalize_ffmetadata.parent.mkdir(parents=True, exist_ok=True)
        self.paths.finalize_ffmetadata.write_text("", encoding="utf-8")
        (self.paths.reports_dir / "finalize-concat.txt").write_text("", encoding="utf-8")

    def tearDown(self):
        self.tmpdir.cleanup()

    def test_build_timed_chapters_groups_segments_and_accumulates(self):
        chapters = build_timed_chapters(self.entries, [1.25, 2.5, 3.0])
        self.assertEqual(chapters, [
            {"id": "001", "title": "Opening", "type": "other", "start_ms": 0, "end_ms": 3750},
            {"id": "002", "title": "Chapter 1", "type": "chapter", "start_ms": 3750, "end_ms": 6750},
        ])

    def test_build_timed_chapters_supports_legacy_and_rejects_mismatch(self):
        self.assertEqual(build_timed_chapters([{}], [1.0])[0]["title"], "Book")
        with self.assertRaisesRegex(ValueError, "duration"):
            build_timed_chapters(self.entries, [1.0])

    def test_render_ffmetadata_escapes_values(self):
        metadata = json.loads(self.paths.book_metadata.read_text(encoding="utf-8"))
        rendered = render_ffmetadata(metadata, [{"title": "Part #1", "start_ms": 0, "end_ms": 1000}])
        self.assertIn("title=A\\=B\\; C\\#D", rendered)
        self.assertIn("artist=One & Two", rendered)
        self.assertIn("description=Line one\\\nLine two", rendered)
        self.assertIn("title=Part \\#1", rendered)
        self.assertIn("TIMEBASE=1/1000", rendered)

    def test_create_m4b_builds_aac_and_verifies_chapters(self):
        commands = []
        probe_calls = 0

        def runner(command):
            nonlocal probe_calls
            commands.append(command)
            if command[0] == "ffprobe":
                probe_calls += 1
                if probe_calls <= 3:
                    return subprocess.CompletedProcess(command, 0, '{"format":{"duration":"1.0"}}', "")
                return subprocess.CompletedProcess(command, 0, json.dumps({
                    "format": {"duration": "3.0", "size": "99"},
                    "streams": [{"codec_type": "audio", "codec_name": "aac", "disposition": {"attached_pic": 0}}],
                    "chapters": [
                        {"start_time": "0.0", "end_time": "2.0", "tags": {"title": "Opening"}},
                        {"start_time": "2.0", "end_time": "3.0", "tags": {"title": "Chapter 1"}},
                    ],
                }), "")
            Path(command[-1]).write_bytes(b"M4B")
            return subprocess.CompletedProcess(command, 0, "", "")

        result = create_m4b(self.paths, self.audio, {"chunks": self.entries}, None, runner)
        self.assertEqual(self.paths.final_m4b.read_bytes(), b"M4B")
        self.assertEqual(result["codec"], "aac")
        ffmpeg = next(command for command in commands if command[0] == "ffmpeg")
        self.assertIn("aac", ffmpeg)
        self.assertIn("64k", ffmpeg)
        self.assertIn("-map_chapters", ffmpeg)

    def test_create_m4b_embeds_supported_cover_and_rejects_bad_cover(self):
        cover = self.root / "cover.jpg"
        cover.write_bytes(b"jpeg")
        commands = []
        probe_calls = 0

        def runner(command):
            nonlocal probe_calls
            commands.append(command)
            if command[0] == "ffprobe":
                probe_calls += 1
                if probe_calls <= 3:
                    return subprocess.CompletedProcess(command, 0, '{"format":{"duration":"1.0"}}', "")
                return subprocess.CompletedProcess(command, 0, json.dumps({
                    "format": {"duration": "3.0", "size": "99"},
                    "streams": [
                        {"codec_type": "audio", "codec_name": "aac", "disposition": {"attached_pic": 0}},
                        {"codec_type": "video", "codec_name": "mjpeg", "disposition": {"attached_pic": 1}},
                    ],
                    "chapters": [
                        {"start_time": "0", "end_time": "2", "tags": {"title": "Opening"}},
                        {"start_time": "2", "end_time": "3", "tags": {"title": "Chapter 1"}},
                    ],
                }), "")
            Path(command[-1]).write_bytes(b"M4B")
            return subprocess.CompletedProcess(command, 0, "", "")

        create_m4b(self.paths, self.audio, {"chunks": self.entries}, cover, runner)
        ffmpeg = next(command for command in commands if command[0] == "ffmpeg")
        self.assertIn(str(cover.resolve()), ffmpeg)
        self.assertIn("attached_pic", ffmpeg)
        bad = self.root / "cover.gif"
        bad.write_bytes(b"gif")
        with self.assertRaisesRegex(ValueError, "JPEG or PNG"):
            create_m4b(self.paths, self.audio, {"chunks": self.entries}, bad, runner)

    def test_create_m4b_removes_temporary_output_on_invalid_probe(self):
        calls = 0

        def runner(command):
            nonlocal calls
            if command[0] == "ffprobe":
                calls += 1
                if calls <= 3:
                    return subprocess.CompletedProcess(command, 0, '{"format":{"duration":"1.0"}}', "")
                return subprocess.CompletedProcess(command, 0, json.dumps({
                    "format": {"duration": "3", "size": "2"},
                    "streams": [{"codec_type": "audio", "codec_name": "mp3", "disposition": {}}],
                    "chapters": [],
                }), "")
            Path(command[-1]).write_bytes(b"bad")
            return subprocess.CompletedProcess(command, 0, "", "")

        with self.assertRaisesRegex(ValueError, "AAC"):
            create_m4b(self.paths, self.audio, {"chunks": self.entries}, None, runner)
        self.assertFalse((self.paths.audio_dir / ".final.tmp.m4b").exists())


if __name__ == "__main__":
    unittest.main()
