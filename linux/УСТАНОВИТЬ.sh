#!/bin/sh
cd -- "$(dirname -- "$0")" || exit 1
if ! command -v python3 >/dev/null 2>&1; then
  printf '%s\n' 'Нужен Python 3 и пакет python3-tk.'
  exit 1
fi
if ! python3 -c 'import tkinter' >/dev/null 2>&1; then
  printf '%s\n' 'Нужен графический модуль Python Tk. Установите пакет python3-tk.'
  exit 1
fi
exec python3 ./installer.py
