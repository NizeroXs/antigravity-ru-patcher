#!/bin/zsh
set -eu
cd -- "${0:A:h}"
if ! command -v python3 >/dev/null 2>&1; then
  /usr/bin/osascript -e 'display dialog "Для экспериментального установщика нужен Python 3. Установите его и повторите попытку." buttons {"Закрыть"} default button 1 with icon caution'
  exit 1
fi
exec python3 ./installer.py
