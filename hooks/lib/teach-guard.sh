#!/bin/bash
# Shared helpers for the teacher plugin's SessionStart hook.
#
# The hook fires in every project where the plugin is enabled, so it checks
# teach_is_learning_project before emitting anything. Everything here only
# reads files; nothing in the hooks directory writes student data.

# These files define helpers only. The event hook explicitly checks its runtime.
. "$SCRIPT_DIR/lib/json.sh"

# Folder where Claude Code was started. CLAUDE_PROJECT_DIR is exported into
# every hook process; the payload's cwd and $PWD are fallbacks.
teach_start_dir() {
  local input="$1" start_dir="${CLAUDE_PROJECT_DIR:-}"

  if [ -z "$start_dir" ] && [ -n "$input" ]; then
    start_dir=$(printf '%s' "$input" | teach_json cwd 2>/dev/null)
  fi

  printf '%s' "${start_dir:-$PWD}"
}

# True when a folder carries the learning marker written during setup, or the
# memory/knowledge_gaps.md file used by versions before 1.9.
teach_has_learning_marker() {
  [ -e "$1/.claude/claude-teacher.json" ] || [ -f "$1/memory/knowledge_gaps.md" ]
}

# Print the nearest learning folder at or above the start folder, so a session
# started in a subfolder such as lessons/chapter-1 still finds its course.
# The search never accepts the home folder or anything above it as a parent
# match: a marker there would turn every project into a learning folder.
teach_find_learning_dir() {
  local folder="$1"

  if teach_has_learning_marker "$folder"; then
    printf '%s' "$folder"
    return 0
  fi

  folder="${folder%/*}"
  while [ -n "$folder" ] && [ "$folder" != "$HOME" ]; do
    if teach_has_learning_marker "$folder"; then
      printf '%s' "$folder"
      return 0
    fi
    folder="${folder%/*}"
  done
  return 1
}

# True when setup has turned this folder into a learning folder. On success
# TEACH_LEARNING_DIR holds that folder. The marker file is authoritative;
# memory/knowledge_gaps.md keeps folders from early versions working.
teach_is_learning_project() {
  local marker
  TEACH_LEARNING_DIR=""

  # Ignore malformed input and subagent activity. Teaching context belongs in
  # the main conversation, not in a background research task.
  printf '%s' "$1" | teach_json main-payload >/dev/null 2>&1 || return 1

  TEACH_LEARNING_DIR=$(teach_find_learning_dir "$(teach_start_dir "$1")") || return 1
  marker="$TEACH_LEARNING_DIR/.claude/claude-teacher.json"
  if [ -e "$marker" ]; then
    # An explicit opt-out wins over the legacy file. Invalid markers do not
    # activate teaching and are never repaired by a read-only hook.
    teach_json marker "$marker" >/dev/null 2>&1
  fi
}

# Path to the folder that holds the student's saved progress.
teach_db_dir() {
  local database_dir="${CLAUDE_TEACHER_DB:-$HOME/.local/share/claude-education}"
  # Relative overrides would refer to different folders after a cd.
  # Also reject filesystem-root paths made entirely of slashes.
  [ -n "${database_dir//\//}" ] || return 1
  case "$database_dir" in
    /*)
      printf '%s' "${database_dir%/}"
      ;;
    *)
      return 1
      ;;
  esac
}

# Read exactly one JSON object. Broken files are left intact for recovery.
teach_read_object() {
  teach_json object "$1" 2>/dev/null
}

# Emit context for Claude in the structured form Claude Code documents.
teach_emit_context() {
  teach_json emit "$1" "$2"
}
