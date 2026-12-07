import importlib.util
import json
from pathlib import Path
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "validate.py"


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value))


class MarketplaceValidationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.assertTrue(SCRIPT.is_file(), "marketplace validator is not implemented")
        spec = importlib.util.spec_from_file_location("marketplace_validate", SCRIPT)
        self.module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.module)
        self.plugin = self.root / "plugins/sample"
        write_json(self.root / ".agents/plugins/marketplace.json", {
            "name": "sample-marketplace", "plugins": [{
                "name": "sample", "source": {"source": "local", "path": "./plugins/sample"},
                "policy": {"installation": "AVAILABLE", "authentication": "ON_INSTALL"},
                "category": "Productivity",
            }],
        })
        write_json(self.root / ".claude-plugin/marketplace.json", {
            "name": "sample-marketplace", "owner": {"name": "Example"},
            "plugins": [{"name": "sample", "source": "./plugins/sample"}],
        })
        identity = {"name": "sample", "version": "0.1.0", "description": "Example"}
        write_json(self.plugin / "plugin.json", {
            "$schema": "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json", **identity,
        })
        write_json(self.plugin / ".claude-plugin/plugin.json", identity)
        skill = self.plugin / "skills/example"
        skill.mkdir(parents=True)
        (skill / "SKILL.md").write_text('---\nname: example\ndescription: "Use when testing."\n---\n\nExample.\n')
        agent = self.plugin / "agents"
        (agent / "codex").mkdir(parents=True)
        (agent / "reviewer.md").write_text('---\nname: reviewer\ndescription: "Review a source."\n---\n\nRead the example skill.\n')
        (agent / "codex/reviewer.toml").write_text('name="reviewer"\ndescription="Review a source."\ndeveloper_instructions="Read the example skill."\n')

    def errors(self):
        return self.module.validate(self.root)

    def test_accepts_coherent_local_marketplace(self):
        self.assertEqual(self.errors(), [])

    def test_rejects_missing_plugin(self):
        (self.plugin / "plugin.json").unlink()
        self.assertTrue(any("plugin.json" in e for e in self.errors()))

    def test_rejects_identity_drift_between_hosts(self):
        write_json(self.plugin / ".claude-plugin/plugin.json", {
            "name": "different", "version": "0.1.0", "description": "Example",
        })
        self.assertTrue(any("identity" in e for e in self.errors()))

    def test_rejects_traversal_even_when_destination_exists(self):
        path = self.root / ".agents/plugins/marketplace.json"
        value = json.loads(path.read_text())
        value["plugins"][0]["source"]["path"] = "./plugins/../plugins/sample"
        write_json(path, value)
        self.assertTrue(any("path" in e for e in self.errors()))

    def test_rejects_symlink_escape(self):
        with tempfile.TemporaryDirectory() as outside:
            (self.root / "escaped").symlink_to(outside, target_is_directory=True)
            path = self.root / ".agents/plugins/marketplace.json"
            value = json.loads(path.read_text())
            value["plugins"][0]["source"]["path"] = "./escaped"
            write_json(path, value)
            self.assertTrue(any("path" in e for e in self.errors()))

    def test_rejects_missing_codex_agent_instructions(self):
        (self.plugin / "agents/codex/reviewer.toml").write_text('name="reviewer"\ndescription="Review."\n')
        self.assertTrue(any("developer_instructions" in e for e in self.errors()))

    def test_rejects_different_plugin_paths_between_catalogs(self):
        path = self.root / ".claude-plugin/marketplace.json"
        value = json.loads(path.read_text())
        value["plugins"][0]["source"] = "./plugins/another"
        write_json(path, value)
        self.assertTrue(any("catalog" in e for e in self.errors()))

    def test_reports_malformed_manifest_without_crashing(self):
        (self.plugin / "plugin.json").write_text('{"name":')
        self.assertTrue(any("JSON" in e for e in self.errors()))


if __name__ == "__main__":
    unittest.main()
