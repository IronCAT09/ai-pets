"""Определение активности ИИ: по времени изменения файлов и по TCP-соединениям."""

import glob
import os
import subprocess
import time


def files_active(patterns, window, now=None):
    """True, если хотя бы один файл по шаблонам менялся не позже window секунд назад."""
    now = time.time() if now is None else now
    for pattern in patterns:
        for path in glob.iglob(os.path.expanduser(pattern), recursive=True):
            try:
                if now - os.path.getmtime(path) <= window:
                    return True
            except OSError:
                continue
    return False


def busy_ports(netstat_output):
    """Локальные порты всех соединений в состоянии ESTABLISHED."""
    ports = set()
    for line in netstat_output.splitlines():
        fields = line.split()
        if len(fields) >= 4 and fields[0] == "TCP" and fields[3] == "ESTABLISHED":
            port = fields[1].rpartition(":")[2]
            if port.isdigit():
                ports.add(int(port))
    return ports


def netstat():
    outputs = []
    for protocol in ("tcp", "tcpv6"):
        result = subprocess.run(
            ["netstat", "-n", "-o", "-p", protocol],
            capture_output=True,
            timeout=10,
            check=True,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        outputs.append(result.stdout.decode("ascii", errors="replace"))
    return "\n".join(outputs)


def port_active(port):
    return port in busy_ports(netstat())


def make_check(agent):
    """Агент работает, если сработал любой из заданных признаков: файлы или порт."""

    def check(now):
        # Файлы первыми: это дешевле netstat и не зависит от его сбоев.
        if "paths" in agent and files_active(
            agent["paths"], agent.get("window", 60), now
        ):
            return True
        return agent["type"] == "port" and port_active(agent["port"])

    return check


def make_source(agents, linger):
    """Функция без аргументов, возвращающая текущие статусы локальных агентов."""
    monitor = Monitor({a["name"]: make_check(a) for a in agents}, linger)

    def snapshot():
        states = monitor.poll()
        return [
            {
                "name": a["name"],
                "color": a.get("color", "#c9c4e0"),
                "working": states[a["name"]],
            }
            for a in agents
        ]

    return snapshot


class Monitor:
    """Опрашивает проверки; после активности держит статус «работает» ещё linger секунд."""

    def __init__(self, checks, linger=0):
        self.checks = checks
        self.linger = linger
        self.last_active = {}

    def poll(self, now=None):
        now = time.time() if now is None else now
        states = {}
        for name, check in self.checks.items():
            try:
                if check(now):
                    self.last_active[name] = now
            except (OSError, subprocess.SubprocessError):
                pass
            last = self.last_active.get(name)
            states[name] = last is not None and now - last <= self.linger
        return states
