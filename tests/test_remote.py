import json
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path

from aipets import remote

AGENTS = [{"name": "Claude", "color": "#d97757", "working": True}]


class ServerTest(unittest.TestCase):
    def setUp(self):
        self.server = remote.make_server("127.0.0.1", 0, "secret", lambda: AGENTS)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        self.url = "http://127.0.0.1:{}".format(self.server.server_address[1])

    def status_code(self, path, headers):
        request = urllib.request.Request(self.url + path, headers=headers)
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        try:
            with opener.open(request, timeout=5) as response:
                return response.status
        except urllib.error.HTTPError as error:
            error.close()
            return error.code

    def test_client_gets_states_with_token(self):
        self.assertEqual(remote.fetch(self.url, "secret"), AGENTS)

    def test_wrong_or_missing_token_is_rejected(self):
        self.assertEqual(self.status_code("/status", {}), 401)
        self.assertEqual(
            self.status_code("/status", {"Authorization": "Bearer nope"}), 401
        )
        with self.assertRaises(OSError):
            remote.fetch(self.url, "nope")

    def test_other_paths_are_not_found(self):
        headers = {"Authorization": "Bearer secret"}
        self.assertEqual(self.status_code("/token.txt", headers), 404)


class ParseTest(unittest.TestCase):
    def test_bad_payloads_are_rejected(self):
        for payload in (
            b"not json",
            b"[]",
            b'{"agents": 5}',
            json.dumps({"agents": [{"name": "a", "working": "yes"}]}).encode(),
            json.dumps({"agents": [AGENTS[0]] * 100}).encode(),
        ):
            with self.subTest(payload=payload[:40]), self.assertRaises(ValueError):
                remote.parse(payload)

    def test_bad_color_is_replaced_and_long_name_cut(self):
        payload = {"agents": [{"name": "x" * 50, "color": "nope", "working": False}]}
        (agent,) = remote.parse(json.dumps(payload).encode())
        self.assertEqual(agent["color"], remote.DEFAULT_COLOR)
        self.assertEqual(len(agent["name"]), remote.MAX_NAME)


class SettingsTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)

    def test_token_is_created_once(self):
        path = self.folder / "token.txt"
        token = remote.load_token(path)
        self.assertGreaterEqual(len(token), 32)
        self.assertEqual(remote.load_token(path), token)

    def test_no_remote_file_means_local_mode(self):
        self.assertIsNone(remote.load_remote(self.folder / "remote.json"))

    def test_remote_file_is_read_and_validated(self):
        path = self.folder / "remote.json"
        path.write_text('{"url": "http://pc:8787", "token": "t"}', encoding="utf-8")
        self.assertEqual(remote.load_remote(path), ("http://pc:8787", "t"))
        for bad in ('{"url": "file:///c:/x", "token": "t"}', '{"url": "http://pc"}', "[]"):
            path.write_text(bad, encoding="utf-8")
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                remote.load_remote(path)


if __name__ == "__main__":
    unittest.main()
