import json
import tempfile
import unittest
from pathlib import Path

from aipets import config


class ConfigTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "config.json"

    def write(self, data):
        self.path.write_text(json.dumps(data), encoding="utf-8")

    def test_defaults_when_file_is_missing(self):
        names = [a["name"] for a in config.load(self.path)]
        self.assertEqual(names, ["Claude", "Gemini", "Codex"])

    def test_file_overrides_defaults(self):
        self.write({"agents": [{"name": "X", "type": "port", "port": 1234}]})
        self.assertEqual([a["name"] for a in config.load(self.path)], ["X"])

    def test_unknown_type_is_rejected(self):
        self.write({"agents": [{"name": "X", "type": "magic"}]})
        with self.assertRaises(ValueError):
            config.load(self.path)

    def test_empty_agent_list_is_rejected(self):
        self.write({"agents": []})
        with self.assertRaises(ValueError):
            config.load(self.path)


if __name__ == "__main__":
    unittest.main()
