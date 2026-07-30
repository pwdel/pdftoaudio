import json
import tempfile
import unittest
from pathlib import Path

from app.pdftoaudio_core.cleanup import (
    clean_job,
    normalize_spoken_markdown,
    plan_sections,
    prepare_section,
)
from app.pdftoaudio_core.jobs import init_job, resolve_job


def echo_runner(payload, schema_path):
    return {
        "section_id": payload["section_id"],
        "source_sha256": payload["source_sha256"],
        "cleaned_text": payload["prepared_text"],
        "changes": payload["deterministic_changes"],
        "unresolved": [],
    }


class CleanupTests(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.project_root = Path(self.tmpdir.name)
        pdf = self.project_root / "book.pdf"
        pdf.write_bytes(b"%PDF")
        init_job(self.project_root, "book", pdf)
        self.paths = resolve_job(self.project_root, "book")
        self.paths.sanitized_text.write_text(
            "Chapter One\n\nFirst paragraph wraps\nacross lines.\n\nChapter Two\n\nSecond paragraph.\n",
            encoding="utf-8",
        )
        self.paths.review_report.write_text(json.dumps({"issues": []}), encoding="utf-8")

    def tearDown(self):
        self.tmpdir.cleanup()

    def test_plan_sections_preserves_text_order_and_digest(self):
        text = "Chapter One\n\nFirst paragraph.\n\nChapter Two\n\nSecond paragraph.\n"
        sections = plan_sections(text, [], max_chars=45)
        self.assertEqual([item["id"] for item in sections], [1, 2])
        self.assertEqual("".join(item["source_text"] for item in sections), text)
        self.assertTrue(all(len(item["source_sha256"]) == 64 for item in sections))

    def test_prepare_section_repairs_pdf_wrapping_and_reviewed_furniture(self):
        section = {
            "id": 1, "source_start_line": 1,
            "source_text": "Header\nA photo-\ncopying example wraps\nacross lines.\n",
            "issues": [{"code": "repeated_page_furniture", "line_start": 1, "line_end": 1}],
        }
        prepared, changes = prepare_section(section)
        self.assertEqual(prepared, "A photocopying example wraps across lines.\n")
        self.assertEqual({item["kind"] for item in changes}, {"removed_furniture", "repaired_word", "joined_paragraph"})

    def test_normalize_spoken_markdown_preserves_inline_token_and_quotes(self):
        text = "Call `print()` and don't alter “quotes” or apostrophes."

        normalized, replacements = normalize_spoken_markdown(text)

        self.assertEqual(normalized, "Call print() and don't alter “quotes” or apostrophes.")
        self.assertEqual(replacements, 1)

    def test_clean_job_assembles_sections_and_reports(self):
        report = clean_job(self.paths, runner=echo_runner, max_chars=50)
        self.assertTrue(self.paths.cleaned_text.exists())
        self.assertTrue(self.paths.cleanup_report.exists())
        self.assertTrue(self.paths.cleanup_markdown.exists())
        self.assertEqual(report["status"], "ok")

    def test_clean_job_normalizes_paired_backticks_and_reports_count(self):
        def markdown_runner(payload, schema):
            output = echo_runner(payload, schema)
            output["cleaned_text"] = output["cleaned_text"].replace("Chapter One", "Chapter `One`")
            return output

        report = clean_job(self.paths, runner=markdown_runner, max_chars=50)

        self.assertNotIn("`", self.paths.cleaned_text.read_text(encoding="utf-8"))
        self.assertEqual(report["markdown_delimiters_removed"], 1)

    def test_clean_job_reuses_digest_matching_outputs(self):
        calls = []
        def runner(payload, schema):
            calls.append(payload["section_id"])
            return echo_runner(payload, schema)
        clean_job(self.paths, runner=runner, max_chars=50)
        first_count = len(calls)
        clean_job(self.paths, runner=runner, max_chars=50)
        self.assertEqual(len(calls), first_count)

    def test_clean_job_rejects_stale_input(self):
        clean_job(self.paths, runner=echo_runner, max_chars=50)
        self.paths.sanitized_text.write_text("Changed source.\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Sanitized text changed"):
            clean_job(self.paths, runner=echo_runner, max_chars=50)

    def test_single_section_run_does_not_assemble_book(self):
        report = clean_job(self.paths, runner=echo_runner, max_chars=50, section_id=1)
        self.assertEqual(report["status"], "partial")
        self.assertFalse(self.paths.cleaned_text.exists())


if __name__ == "__main__":
    unittest.main()
