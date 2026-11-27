#!/bin/bash
# Runs only when evals are started with --scaffold. It turns the temporary
# eval workspace into a learning folder with one studied topic.
#
# The eval runner gives every case a throwaway home folder. This script only
# writes there: it stops if the home folder is not a temporary one, so it can
# never touch a real student's progress.
case "$HOME" in
  /tmp/*|/private/tmp/*|/var/folders/*|/private/var/folders/*) ;;
  *) echo "Refusing to write: HOME is not a temporary eval folder." >&2; exit 1 ;;
esac

PROGRESS="$HOME/.local/share/claude-education"
mkdir -p .claude "$PROGRESS/topics"
printf '%s\n' '{"schema_version": 2, "enabled": true, "learning_type": "project", "topic": "Python basics", "course": "python"}' \
  > .claude/claude-teacher.json
printf '%s\n' '{"name": "Sam", "interests": ["football"], "courses": {"python": {"title": "Python basics"}}}' \
  > "$PROGRESS/student.json"
printf '%s\n' '{"schema_version": 2, "last_session": "2026-01-01", "current_topic": "Variables"}' \
  > "$PROGRESS/dashboard.json"
printf '%s\n' '{"name": "Variables", "slug": "variables", "course": "python", "status": "learned", "depth": "surface", "next_review": "2026-01-02", "review_interval_days": 1}' \
  > "$PROGRESS/topics/variables.json"
