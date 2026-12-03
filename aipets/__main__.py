"""Запуск: pythonw -m aipets"""

import ctypes
from pathlib import Path
from tkinter import messagebox

from . import config
from .overlay import Overlay

ROOT = Path(__file__).resolve().parent.parent


def main():
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except (AttributeError, OSError):
        pass
    try:
        agents = config.load(ROOT / "config.json")
    except (OSError, ValueError) as error:
        messagebox.showerror("AI Pets", f"Ошибка в config.json:\n{error}")
        return
    Overlay(agents, ROOT / "position.json").run()


if __name__ == "__main__":
    main()
