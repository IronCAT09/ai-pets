import runpy
import sys
import unittest
from pathlib import Path
from unittest import mock

SCRIPT = str(Path(__file__).resolve().parent.parent / "serve.pyw")


class ServeScriptTest(unittest.TestCase):
    def test_command_line_options_reach_the_server(self):
        argv = [SCRIPT, "--host", "0.0.0.0"]
        with mock.patch("aipets.__main__.main") as main, mock.patch.object(sys, "argv", argv):
            runpy.run_path(SCRIPT)
        main.assert_called_once_with(["--serve", "--host", "0.0.0.0"])


if __name__ == "__main__":
    unittest.main()
