"""Список отслеживаемых ИИ: значения по умолчанию или config.json."""

import json

DEFAULT_AGENTS = [
    {
        "name": "Claude",
        "type": "files",
        "paths": ["~/.claude/projects/**/*.jsonl"],
        "window": 60,
        "color": "#d97757",
    },
    {
        "name": "Gemini",
        "type": "port",
        "port": 4000,  # запросы через LiteLLM
        "paths": ["~/.gemini/tmp/*/chats/**/*.jsonl"],  # сессии Gemini CLI
        "window": 60,
        "color": "#4f8df7",
    },
    {
        "name": "Codex",
        "type": "files",
        "paths": ["~/.codex/sessions/**/*.jsonl"],
        "window": 60,
        "color": "#35b58a",
    },
]

REQUIRED_KEY = {"files": "paths", "port": "port"}


def load(path):
    try:
        with open(path, encoding="utf-8-sig") as file:
            agents = json.load(file)["agents"]
    except FileNotFoundError:
        return DEFAULT_AGENTS
    except KeyError:
        raise ValueError("в config.json нет списка agents") from None
    if not agents:
        raise ValueError("список agents пуст")
    for agent in agents:
        key = REQUIRED_KEY.get(agent.get("type"))
        if "name" not in agent or key is None or key not in agent:
            raise ValueError(f"неверное описание агента: {agent}")
    return agents
