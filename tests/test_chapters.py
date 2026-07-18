import json
import tempfile
import unittest
from pathlib import Path

from app.pdftoaudio_core.chapters import (
    detect_chapter_boundaries,
    plan_chapters,
    validate_chapter_plan,
)
from app.pdftoaudio_core.jobs import init_job, resolve_job


SAMPLE = """Praise for This Book

Wonderful. — A Reader

Copyright

Copyright 2026 Example Press.

Preface

Why this book exists.

Chapter 1: Begin

First chapter text.

Appendix A: Details

Reference material.
"""


class ChapterTests(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.root = Path(self.tmpdir.name)
        pdf = self.root / "book.pdf"
        pdf.write_bytes(b"%PDF")
        init_job(self.root, "sample-book", pdf)
        self.paths = resolve_job(self.root, "sample-book")
        self.paths.cleaned_text.write_text(SAMPLE, encoding="utf-8")

    def tearDown(self):
        self.tmpdir.cleanup()

    def test_detects_front_matter_chapters_and_appendix(self):
        chapters = detect_chapter_boundaries(SAMPLE)
        self.assertEqual(
            [(item["title"], item["type"]) for item in chapters],
            [
                ("Praise for This Book", "testimonials"),
                ("Copyright", "copyright"),
                ("Preface", "preface"),
                ("Chapter 1: Begin", "chapter"),
                ("Appendix A: Details", "appendix"),
            ],
        )
        self.assertEqual(chapters[0]["start_character"], 0)
        self.assertEqual(chapters[-1]["end_character"], len(SAMPLE))
        self.assertTrue(all(a["end_character"] == b["start_character"] for a, b in zip(chapters, chapters[1:])))

    def test_leading_text_becomes_opening(self):
        chapters = detect_chapter_boundaries("Loose text.\n\nChapter 1: Start\n\nBody.\n")
        self.assertEqual(chapters[0]["title"], "Opening")
        self.assertEqual(chapters[0]["type"], "other")

    def test_detects_isolated_numbered_heading_without_punctuation(self):
        text = "1 The Cat Ate My Source Code\n\nBody.\n\n4 Good-Enough Software\n\nMore.\n"
        chapters = detect_chapter_boundaries(text)
        self.assertEqual(
            [(item["title"], item["type"]) for item in chapters],
            [("1 The Cat Ate My Source Code", "chapter"), ("4 Good-Enough Software", "chapter")],
        )

    def test_plan_writes_default_metadata_and_includes_front_matter(self):
        report = plan_chapters(self.paths)
        saved = json.loads(self.paths.chapters_manifest.read_text(encoding="utf-8"))
        metadata = json.loads(self.paths.book_metadata.read_text(encoding="utf-8"))
        self.assertEqual(report["included"], 5)
        self.assertTrue(all(item["included"] for item in saved["chapters"]))
        self.assertEqual(metadata["title"], "Sample Book")
        self.assertEqual(metadata["authors"], [])
        self.assertIsNone(metadata["cover"])

    def test_plan_can_exclude_front_matter(self):
        report = plan_chapters(self.paths, exclude_front_matter=True)
        saved = json.loads(self.paths.chapters_manifest.read_text(encoding="utf-8"))
        excluded = {item["type"] for item in saved["chapters"] if not item["included"]}
        self.assertEqual(excluded, {"testimonials", "copyright", "preface"})
        self.assertEqual(report["excluded"], 3)

    def test_plan_refuses_to_overwrite_edits(self):
        plan_chapters(self.paths)
        with self.assertRaises(FileExistsError):
            plan_chapters(self.paths)

    def test_validation_rejects_stale_digest(self):
        plan_chapters(self.paths)
        self.paths.cleaned_text.write_text(SAMPLE + "changed", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "stale"):
            validate_chapter_plan(self.paths)

    def test_validation_rejects_gap_overlap_and_empty_title(self):
        plan_chapters(self.paths)
        plan = json.loads(self.paths.chapters_manifest.read_text(encoding="utf-8"))
        for field, value, message in (
            ("start_character", 1, "contiguous"),
            ("end_character", plan["chapters"][1]["end_character"] + 1, "digest"),
            ("title", "", "title"),
        ):
            broken = json.loads(json.dumps(plan))
            broken["chapters"][0][field] = value
            self.paths.chapters_manifest.write_text(json.dumps(broken), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, message):
                validate_chapter_plan(self.paths)

    def test_validation_rejects_contiguous_offset_edits(self):
        plan_chapters(self.paths)
        plan = json.loads(self.paths.chapters_manifest.read_text(encoding="utf-8"))
        plan["chapters"][0]["end_character"] += 1
        plan["chapters"][1]["start_character"] += 1
        self.paths.chapters_manifest.write_text(json.dumps(plan), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "digest"):
            validate_chapter_plan(self.paths)


if __name__ == "__main__":
    unittest.main()
