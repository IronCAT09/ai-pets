import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from aipets import config, detect


class CombinedSignalsTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.agent = {
            "name": "Gemini",
            "type": "port",
            "port": 4000,
            "paths": [str(self.root / "*.jsonl")],
            "window": 60,
        }

    def check(self, port_busy):
        with mock.patch.object(detect, "port_active", return_value=port_busy):
            return detect.make_check(self.agent)(1000)

    def session(self, mtime):
        path = self.root / "session.jsonl"
        path.write_text("x", encoding="utf-8")
        os.utime(path, (mtime, mtime))

    def test_either_signal_means_working(self):
        self.assertFalse(self.check(port_busy=False))
        self.assertTrue(self.check(port_busy=True))
        self.session(990)
        self.assertTrue(self.check(port_busy=False))

    def test_old_session_is_idle(self):
        self.session(100)
        self.assertFalse(self.check(port_busy=False))

    def test_session_is_seen_even_if_netstat_fails(self):
        self.session(990)
        with mock.patch.object(detect, "port_active", side_effect=OSError):
            self.assertTrue(detect.make_check(self.agent)(1000))


class DefaultGeminiTest(unittest.TestCase):
    def test_defaults_cover_gemini_cli_sessions(self):
        agent = next(a for a in config.DEFAULT_AGENTS if a["name"] == "Gemini")
        self.assertEqual(agent["port"], 4000)
        with tempfile.TemporaryDirectory() as home:
            chats = Path(home, ".gemini", "tmp", "utm", "chats")
            chats.mkdir(parents=True)
            (chats / "session-2026-12-04T15-00-abc.jsonl").write_text("x", "utf-8")
            with mock.patch.dict(os.environ, {"USERPROFILE": home, "HOME": home}):
                self.assertTrue(detect.files_active(agent.get("paths", []), 60))


if __name__ == "__main__":
    unittest.main()
