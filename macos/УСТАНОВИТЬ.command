#!/bin/zsh
set -eu
KIT_DIR="${0:A:h}"
if [ -d "${KIT_DIR}/macos" ]; then
  PROJECT_DIR="${KIT_DIR}"
else
  PROJECT_DIR="${KIT_DIR:h}"
fi
if [ -f "${PROJECT_DIR}/runtime/node" ]; then
  /usr/bin/xattr -d com.apple.quarantine "${PROJECT_DIR}/runtime/node" 2>/dev/null || true
fi
exec /usr/bin/osascript -l JavaScript "${PROJECT_DIR}/macos/gui.js" --project "${PROJECT_DIR}"
