"""Передача статусов на другой ПК: мини веб-сервер и клиент к нему."""

import hmac
import json
import re
import secrets
import socket
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

DEFAULT_PORT = 8787
DEFAULT_COLOR = "#c9c4e0"
MAX_AGENTS = 12
MAX_NAME = 12
MAX_BYTES = 16 * 1024


def make_server(host, port, token, get_agents):
    """Сервер, отдающий GET /status только с верным токеном."""
    expected = f"Bearer {token}".encode()

    class Handler(BaseHTTPRequestHandler):
        timeout = 10

        def do_GET(self):
            given = self.headers.get("Authorization", "").encode()
            if not hmac.compare_digest(given, expected):
                self.send_error(401)
            elif self.path != "/status":
                self.send_error(404)
            else:
                body = json.dumps({"agents": get_agents()}).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

        def log_message(self, *args):
            pass  # под pythonw нет stderr

    class Server(ThreadingHTTPServer):
        # В Windows SO_REUSEADDR позволяет двум процессам занять один порт.
        allow_reuse_address = False
        address_family = socket.AF_INET6 if ":" in host else socket.AF_INET

    return Server((host, port), Handler)


class NoRedirect(urllib.request.HTTPRedirectHandler):
    """Переадресация унесла бы токен на чужой адрес."""

    def redirect_request(self, *args):
        return None


def parse(body):
    """Проверяет ответ сервера: это данные из сети, доверять им нельзя."""
    if len(body) > MAX_BYTES:
        raise ValueError("слишком большой ответ")
    data = json.loads(body)
    agents = data.get("agents") if isinstance(data, dict) else None
    if not isinstance(agents, list) or len(agents) > MAX_AGENTS:
        raise ValueError("неверный список агентов")
    result = []
    for agent in agents:
        if not (
            isinstance(agent, dict)
            and isinstance(agent.get("name"), str)
            and isinstance(agent.get("working"), bool)
        ):
            raise ValueError("неверное описание агента")
        color = agent.get("color")
        if not (isinstance(color, str) and re.fullmatch("#[0-9a-fA-F]{6}", color)):
            color = DEFAULT_COLOR
        result.append(
            {
                "name": agent["name"][:MAX_NAME],
                "color": color,
                "working": agent["working"],
            }
        )
    return result


def fetch(url, token, timeout=4):
    """Статусы с сервера. OSError — нет связи, ValueError — неверный ответ."""
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect)
    request = urllib.request.Request(
        url.rstrip("/") + "/status", headers={"Authorization": f"Bearer {token}"}
    )
    with opener.open(request, timeout=timeout) as response:
        return parse(response.read(MAX_BYTES + 1))


def load_token(path):
    """Читает токен из файла, при первом запуске создаёт его."""
    try:
        token = path.read_text(encoding="utf-8-sig").strip()
    except FileNotFoundError:
        token = secrets.token_urlsafe(32)
        path.write_text(token, encoding="utf-8")
    if not token or not token.isascii():
        raise ValueError(f"неверный токен в {path.name}: удалите файл")
    return token


def load_remote(path):
    """(url, token) из remote.json или None, если файла нет."""
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except FileNotFoundError:
        return None
    url = data.get("url") if isinstance(data, dict) else None
    token = data.get("token") if isinstance(data, dict) else None
    if not (
        isinstance(url, str)
        and urllib.parse.urlsplit(url).scheme in ("http", "https")
        and isinstance(token, str)
        and token
        and token.isascii()
    ):
        raise ValueError('в remote.json нужны "url" (http://...) и "token"')
    return url, token
