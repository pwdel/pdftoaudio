import unittest

from app.pdftoaudio_core.tts_validation import blocking_findings, validate_tts_text


class TtsValidationTests(unittest.TestCase):
    def test_ssml_sensitive_characters_warn_without_blocking(self):
        report = validate_tts_text("A & B < C > D.", "chunks/001.txt")
        self.assertEqual({item["code"] for item in report["warnings"]}, {"tts_sensitive_character"})
        self.assertEqual(blocking_findings(report), [])

    def test_controls_replacement_and_long_sentences_block(self):
        text = "bad\x01 replacement \ufffd " + ("word " * 120) + "."
        codes = {item["code"] for item in blocking_findings(validate_tts_text(text, "x"))}
        self.assertEqual(codes, {"unsafe_control", "replacement_character", "long_sentence"})

    def test_empty_text_blocks(self):
        report = validate_tts_text(" \n", "x")
        self.assertEqual(blocking_findings(report)[0]["code"], "empty_text")

    def test_unpaired_and_fenced_backticks_block(self):
        unpaired = validate_tts_text("Say `token aloud.", "x")
        fenced = validate_tts_text("```python\nprint('hello')\n```", "x")

        self.assertEqual(
            {item["code"] for item in blocking_findings(unpaired)},
            {"markdown_backtick"},
        )
        self.assertEqual(
            {item["code"] for item in blocking_findings(fenced)},
            {"markdown_backtick"},
        )


if __name__ == "__main__":
    unittest.main()
