import os
import socket
import tempfile
import unittest
from pathlib import Path

from aipets import detect

NETSTAT = """
Активные подключения

  Имя    Локальный адрес        Внешний адрес          Состояние       PID
  TCP    0.0.0.0:4000           0.0.0.0:0              LISTENING       100
  TCP    127.0.0.1:4000         127.0.0.1:51000        TIME_WAIT       0
  TCP    127.0.0.1:51002        127.0.0.1:4000         ESTABLISHED     200
  TCP    [::1]:4001             [::1]:51004            ESTABLISHED     100
"""


class FilesDetectorTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.pattern = str(self.root / "**" / "*.jsonl")

    def make(self, name, mtime):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("x", encoding="utf-8")
        os.utime(path, (mtime, mtime))

    def test_recent_nested_file_means_active(self):
        self.make("a/b/session.jsonl", 990)
        self.assertTrue(detect.files_active([self.pattern], 60, now=1000))

    def test_old_file_means_idle(self):
        self.make("session.jsonl", 100)
        self.assertFalse(detect.files_active([self.pattern], 60, now=1000))

    def test_no_files_means_idle(self):
        self.assertFalse(detect.files_active([self.pattern], 60, now=1000))


class PortDetectorTest(unittest.TestCase):
    def test_only_established_server_side_counts(self):
        self.assertEqual(detect.busy_ports(NETSTAT), {51002, 4001})

    def test_listening_and_time_wait_are_idle(self):
        self.assertNotIn(4000, detect.busy_ports(NETSTAT))


class RealConnectionTest(unittest.TestCase):
    def test_server_port_is_active_only_while_client_is_connected(self):
        with socket.create_server(("127.0.0.1", 0)) as server:
            port = server.getsockname()[1]
            self.assertFalse(detect.port_active(port))
            with socket.create_connection(("127.0.0.1", port)):
                connection, _ = server.accept()
                with connection:
                    self.assertTrue(detect.port_active(port))


class MonitorTest(unittest.TestCase):
    def test_linger_keeps_agent_working_briefly(self):
        answers = iter([True, False, False])
        monitor = detect.Monitor({"g": lambda now: next(answers)}, linger=5)
        self.assertEqual(monitor.poll(now=100), {"g": True})
        self.assertEqual(monitor.poll(now=103), {"g": True})
        self.assertEqual(monitor.poll(now=106), {"g": False})

    def test_failing_check_does_not_break_others(self):
        def boom(now):
            raise OSError("no netstat")

        monitor = detect.Monitor({"a": boom, "b": lambda now: True})
        self.assertEqual(monitor.poll(now=1), {"a": False, "b": True})


if __name__ == "__main__":
    unittest.main()
