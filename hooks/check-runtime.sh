#!/bin/bash
# Optional read-only diagnostic; normal setup does not run this check.
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
. "$SCRIPT_DIR/lib/runtime.sh"
if teach_detect_runtime; then
  printf 'The session-start progress summary can run (%s). No extra installation is needed.\n' "$TEACH_JSON_RUNTIME"
else
  cat <<'STATUS'
The session-start progress summary is unavailable: no working jq or Python 3.8+ was found on PATH.
Lessons can continue without installing anything. The tutor loads and saves progress
itself during the lesson. You can also say "save this" or "I'm done for today".
This check does not verify that any progress has been saved.
STATUS
  exit 1
fi
