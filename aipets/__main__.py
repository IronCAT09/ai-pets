"""Запуск: pythonw -m aipets [--serve [--host АДРЕС] [--port ПОРТ]]

Без параметров открывает оверлей: локальный или, если есть remote.json, удалённый.
"""

import argparse
import ctypes
import functools
import http.client
import subprocess
import sys
import threading
import time
from pathlib import Path
from tkinter import messagebox

from . import config, detect, remote
from .overlay import POLL_SECONDS, Overlay

ROOT = Path(__file__).resolve().parent.parent
LINGER_SECONDS = 6


def local_source():
    return detect.make_source(config.load(ROOT / "config.json"), LINGER_SECONDS)


def serve(host, port):
    """Опрашивает локальных агентов и отдаёт статусы по сети; окна нет."""
    source = local_source()
    token = remote.load_token(ROOT / "token.txt")
    latest = [source()]

    def poll():
        while True:
            time.sleep(POLL_SECONDS)
            try:
                latest[0] = source()
            except (OSError, subprocess.SubprocessError, http.client.HTTPException):
                latest[0] = []

    server = remote.make_server(host, port, token, lambda: latest[0])
    threading.Thread(target=poll, daemon=True).start()
    if sys.stdout:  # под pythonw консоли нет
        print(f"Сервер: {host}:{port}, токен в {ROOT / 'token.txt'}. Стоп: Ctrl+C")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


def main(argv=None):
    parser = argparse.ArgumentParser(prog="aipets")
    parser.add_argument("--serve", action="store_true", help="сервер статусов без окна")
    parser.add_argument("--host", default="127.0.0.1", help="0.0.0.0 — для локальной сети")
    parser.add_argument("--port", type=int, default=remote.DEFAULT_PORT)
    args = parser.parse_args(argv)
    try:
        if args.serve:
            serve(args.host, args.port)
            return
        settings = remote.load_remote(ROOT / "remote.json")
        if settings:
            source = functools.partial(remote.fetch, *settings)
        else:
            source = local_source()
    except (OSError, ValueError) as error:
        messagebox.showerror("AI Pets", f"Не удалось запустить:\n{error}")
        return
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except (AttributeError, OSError):
        pass
    Overlay(source, ROOT / "position.json", ROOT / "view.json", ROOT / "stats.json").run()


if __name__ == "__main__":
    main()
