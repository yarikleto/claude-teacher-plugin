#!/bin/bash
# SessionStart: in a learning folder, tell Claude where the teaching rules are
# and summarize the student's saved progress. Reads files; writes nothing.

HOOK_INPUT=$(cat)

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=lib/teach-guard.sh
. "$SCRIPT_DIR/lib/teach-guard.sh"

# The summary is a convenience. Without jq or Python the tutor loads progress itself.
teach_detect_runtime || exit 0

teach_is_learning_project "$HOOK_INPUT" || exit 0

DB_DIR=$(teach_db_dir) || exit 0
TODAY=$(date +%Y-%m-%d)
PLUGIN_ROOT="${CLAUDE_PLUGIN_ROOT:-${SCRIPT_DIR%/hooks}}"
MARKER_FILE="$TEACH_LEARNING_DIR/.claude/claude-teacher.json"

TEACHING_RULES="This is a learning folder set up with the teacher plugin.
Teach using the plugin's Tutor output style. If that style is not active in this
session, read $PLUGIN_ROOT/output-styles/tutor.md and follow it."

if [ ! -f "$DB_DIR/student.json" ]; then
  CONTEXT="$TEACHING_RULES

No saved progress was found for this student.
Use the start-learning skill to finish setup before teaching."
  teach_emit_context "SessionStart" "$CONTEXT"
  exit 0
fi
# Only the few fields the summary shows are passed on, never whole files.
if ! STUDENT_PROFILE=$(teach_json profile-fields "$DB_DIR/student.json"); then
  CONTEXT="$TEACHING_RULES

The student profile could not be read as a JSON object.
Preserve the file and help recover it; do not overwrite or reset it automatically."
  teach_emit_context "SessionStart" "$CONTEXT"
  exit 0
fi

DASHBOARD='{}'
if [ -f "$DB_DIR/dashboard.json" ]; then
  if ! DASHBOARD=$(teach_json overview-fields "$DB_DIR/dashboard.json"); then
    CONTEXT="$TEACHING_RULES

The progress overview file could not be read as a JSON object.
Preserve it; the topic and quiz records remain the source of truth."
    teach_emit_context "SessionStart" "$CONTEXT"
    exit 0
  fi
fi

# Folders set up before 1.9 have no marker file, only memory/knowledge_gaps.md.
MARKER='{}'
MARKER_VERSION=1
if [ -f "$MARKER_FILE" ]; then
  MARKER=$(teach_json marker-fields "$MARKER_FILE") || exit 0
  MARKER_VERSION=$(teach_json marker-version "$MARKER_FILE")
fi

# The tutor saves with one visible command. Spelling it out here means saving
# does not depend on a skill having been loaded first. The example carries this
# folder's real course id, or no course field when the folder has none.
SESSION_ID=$(printf '%s' "$HOOK_INPUT" | teach_json session)
COURSE_ID=$(printf '%s' "$MARKER" | teach_json course-id)
COURSE_FIELD=""
if [ -n "$COURSE_ID" ]; then
  COURSE_FIELD="\"course\": \"$COURSE_ID\", "
fi
HOW_TO_SAVE="How to record progress: in the same turn, first load the save-progress skill
(it is what allows the save command), then run the save helper with the Bash tool,
the request as one single-quoted JSON argument. For example, after explaining a
topic the student had not been taught before:

python3 -I -B \"$PLUGIN_ROOT/scripts/progress.py\" taught '{\"session\": \"${SESSION_ID:-unknown}\", ${COURSE_FIELD}\"name\": \"<topic name>\", \"explain_level\": 2}'

Every operation and the rules for using them are in
$PLUGIN_ROOT/references/saving-progress.md."

# Read each topic once. Skip corrupt records without losing valid ones.
PROGRESS_SUMMARY=$(teach_json review-files \
  "$DB_DIR/topics" "$TODAY" "$STUDENT_PROFILE" "$DASHBOARD" "$MARKER") || exit 0

# A session also "starts" after /clear, a resume, or context compaction.
# Only a fresh start is the moment to greet the student.
SESSION_SOURCE=$(printf '%s' "$HOOK_INPUT" | teach_json source)
if [ "$SESSION_SOURCE" = "startup" ] || [ -z "$SESSION_SOURCE" ]; then
  NEXT_STEP="Greet the student briefly. When reviews are due, offer a short review
before new material. Their own request always comes first."
else
  NEXT_STEP="The lesson is already under way: do not greet again or restart it.
Continue from where the conversation left off."
fi

SETUP_NOTE=""
if [ "${MARKER_VERSION:-1}" -lt 2 ] 2>/dev/null; then
  SETUP_NOTE="

This folder was set up by an earlier version of the plugin. Offer once to refresh
the setup with the start-learning skill; it keeps all saved progress."
fi

CONTEXT="$TEACHING_RULES

$PROGRESS_SUMMARY

$HOW_TO_SAVE

$NEXT_STEP$SETUP_NOTE"
teach_emit_context "SessionStart" "$CONTEXT"
