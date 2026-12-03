#!/bin/sh
cd -- "$(dirname -- "$0")" || exit 1

show_error() {
  msg="$1"
  printf '%s\n' "$msg"
  if [ -n "${DISPLAY:-}" ] || [ -n "${WAYLAND_DISPLAY:-}" ]; then
    if command -v zenity >/dev/null 2>&1; then
      zenity --error --title='Патч Antigravity 2.37.0' --text="$msg" >/dev/null 2>&1 || true
    elif command -v kdialog >/dev/null 2>&1; then
      kdialog --title 'Патч Antigravity 2.37.0' --error "$msg" >/dev/null 2>&1 || true
    elif command -v xmessage >/dev/null 2>&1; then
      xmessage -center "$msg" >/dev/null 2>&1 || true
    fi
  fi
}

if ! command -v python3 >/dev/null 2>&1; then
  show_error 'Нужен Python 3 и пакет python3-tk.'
  exit 1
fi
if ! python3 -c 'import tkinter' >/dev/null 2>&1; then
  show_error 'Нужен графический модуль Python Tk. Установите пакет python3-tk.'
  exit 1
fi
exec python3 ./installer.py
