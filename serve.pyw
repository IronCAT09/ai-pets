"""Сервер статусов в фоне. Без параметров доступен только с этого ПК (SSH-туннель)."""

import sys

from aipets.__main__ import main

main(["--serve", *sys.argv[1:]])
