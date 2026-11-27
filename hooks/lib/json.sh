#!/bin/bash
# Fixed JSON operations. Input values are data, never executable expressions.
# Loading helpers does not run checks or exit the calling hook.
. "$SCRIPT_DIR/lib/runtime.sh"

teach_json() {
  if [ "$TEACH_JSON_RUNTIME" = python3 ]; then
    # Isolated mode ignores PYTHONPATH, user packages, and the working directory.
    python3 -I -B "$SCRIPT_DIR/lib/json_fallback.py" "$@"
    return $?
  fi

  if [ "$TEACH_JSON_RUNTIME" != jq ]; then
    return 1
  fi

  local operation="$1"
  shift
  case "$operation" in
    cwd)
      jq -r '.cwd | select(type == "string")'
      ;;
    source)
      jq -r '.source | select(type == "string")'
      ;;
    course-id)
      jq -r '.course | select(type == "string") | select(test("^[a-z0-9]+(-[a-z0-9]+)*$"))'
      ;;
    profile-fields|overview-fields|marker-fields)
      # One JSON object from a file, cut down to the few fields the summary
      # shows. Fixed filters keep this working on jq 1.5.
      local fields
      case "$operation" in
        profile-fields) fields='{name}' ;;
        overview-fields) fields='{last_session, current_topic}' ;;
        marker-fields) fields='{topic, course}' ;;
      esac
      jq -ecs "
        if length == 1 and (.[0] | type == \"object\") then
          .[0] | $fields
        else
          empty
        end
      " "$1"
      ;;
    session)
      jq -r '.session_id | select(type == "string") | select(test("^[A-Za-z0-9_-]{1,80}$"))'
      ;;
    main-payload)
      jq -se '
        length == 1 and (.[0] | type == "object" and .agent_id == null)
      ' >/dev/null
      ;;
    marker)
      jq -se '
        length == 1 and (
          .[0] | type == "object" and ((has("enabled") | not) or .enabled == true)
        )
      ' "$1" >/dev/null
      ;;
    marker-version)
      jq -r '.schema_version | if type == "number" then floor else 1 end' "$1"
      ;;
    object)
      jq -ecs '
        if length == 1 and (.[0] | type == "object") then
          .[0]
        else
          empty
        end
      ' "$1"
      ;;
    emit)
      jq -n --arg event "$1" --arg context "$2" '{
        hookSpecificOutput: {
          hookEventName: $event,
          additionalContext: $context
        }
      }'
      ;;
    review-files)
      local directory="$1" today="$2" profile="$3" dashboard="$4" marker="$5"
      local topic_file

      for topic_file in "$directory"/*.json; do
        [ -f "$topic_file" ] || continue
        teach_json object "$topic_file" || continue
      done | TZ=UTC jq -sr \
        --arg today "$today" \
        --argjson profile "$profile" \
        --argjson dashboard "$dashboard" \
        --argjson marker "$marker" \
        -f "$SCRIPT_DIR/lib/review-context.jq"
      ;;
    *)
      return 1
      ;;
  # Invalid JSON is expected input: return failure without interrupting Claude.
  esac 2>/dev/null
}
