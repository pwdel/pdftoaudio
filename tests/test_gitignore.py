import unittest
from pathlib import Path


class GitignoreTests(unittest.TestCase):
    def test_local_documents_jobs_and_secrets_remain_ignored(self):
        project_root = Path(__file__).resolve().parents[1]
        gitignore = (project_root / ".gitignore").read_text(encoding="utf-8")

        for pattern in (
            "*.pdf",
            "*.mp3",
            "*.wav",
            ".direnv/",
            ".venv/",
            "__pycache__/",
            "audio/",
            "books/*",
            "jobs/",
            "secrets/*",
        ):
            with self.subTest(pattern=pattern):
                self.assertIn(pattern, gitignore)

    def test_gitattributes_marks_text_and_binary_assets(self):
        project_root = Path(__file__).resolve().parents[1]
        gitattributes = (project_root / ".gitattributes").read_text(encoding="utf-8")

        for pattern in (
            "* text=auto eol=lf",
            "*.pdf binary",
            "*.jpg binary",
            "*.mp3 binary",
            "*.wav binary",
            "*.sqlite3 binary",
        ):
            with self.subTest(pattern=pattern):
                self.assertIn(pattern, gitattributes)


if __name__ == "__main__":
    unittest.main()
