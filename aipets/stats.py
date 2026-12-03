"""Счётчики побед в stats.json."""

import json
import os


def load(path):
    """{имя: победы}; всё испорченное отбрасывается."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    if not isinstance(data, dict):
        return {}
    return {name: n for name, n in data.items() if type(n) is int and n >= 0}


def save(path, wins):
    """Пишет через временный файл, чтобы обрыв не обнулил накопленное."""
    temporary = path.with_name(path.name + ".tmp")
    try:
        temporary.write_text(json.dumps(wins), encoding="utf-8")
        os.replace(temporary, path)
    except OSError:
        pass  # попробуем снова на следующей победе


def short(number):
    return str(number) if number < 1000 else f"{min(number // 1000, 999)}k"
