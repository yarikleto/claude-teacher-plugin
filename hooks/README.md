# Reading the hook code

The plugin registers one hook. Start with [hooks.json](hooks.json): it runs
[session-start.sh](session-start.sh) with Bash when a Claude Code session
starts. The path is passed as a separate argument, not through a shell string.

## What session-start.sh does, in order

1. Reads the event's JSON from stdin and loads the helper definitions.
2. Checks for a working jq or Python. With neither, it exits silently.
3. Checks that this is a learning folder; in any other folder it exits silently.
4. Reads the student's profile, the overview file and the topic records.
5. Prints JSON containing a short summary for Claude.

The summary names what is being learned in this folder, up to five topics in
each of three lists (overdue, due today, weak), and how many topics in other
courses are due. It also tells Claude where the teaching rules are, shows the
exact command for recording progress with the save helper (after loading the
save-progress skill, which is what allows that command), and says whether
to greet the student (a fresh start) or carry on (after `/clear`, a resume or
context compaction).

## What it reads and what it never does

It reads the event payload, the folder's `.claude/claude-teacher.json` (or the
existence of `memory/knowledge_gaps.md` from early versions), and the JSON files
in the progress folder. That folder is `~/.local/share/claude-education` unless
`CLAUDE_TEACHER_DB` names another absolute path. The learning folder is the one
Claude Code was started in, or the nearest folder above it that has the marker;
the home folder is never accepted as such a parent.

The hook code writes no files, makes no network requests, installs nothing and
runs nothing from its input. A test in
[tests/test_repository_rules.py](../tests/test_repository_rules.py) fails if a
hook script contains a network or file-changing command, or if the Python
fallback imports anything beyond a short list of standard modules. Labels from
student files are passed to Claude as data, cut to one short line each.

## Helper files

- [lib/teach-guard.sh](lib/teach-guard.sh) finds the learning folder, honours
  `"enabled": false`, ignores subagent events, resolves the progress folder and
  formats the output.
- [lib/runtime.sh](lib/runtime.sh) checks which of jq and Python is usable. It
  avoids Apple's Python placeholder when developer tools are absent.
- [lib/json.sh](lib/json.sh) lists every JSON operation the hook uses. Each one
  runs in jq or is passed by name to [lib/json_fallback.py](lib/json_fallback.py).
- [lib/review-context.jq](lib/review-context.jq) builds the summary in jq.
  The Python fallback has named functions for the same calculation.

Loading a shell helper only defines functions. The Python fallback uses the
standard library; `-I` isolates imports and `-B` prevents cache-file writes.

## Failures

A disabled folder, malformed data and missing tools are normal reasons to stay
silent. A broken profile or overview file is reported to Claude with an
instruction to preserve it. Python programming errors are left visible.

[check-runtime.sh](check-runtime.sh) is an optional read-only diagnostic. It
reports whether the summary can run; it is not part of setup and does not
verify that anything was saved. The [hook tests](../tests/test_hooks.py)
exercise jq and Python separately.

## Not a hook: the save helper

Saving is done by [../scripts/progress.py](../scripts/progress.py), which
Claude runs as a visible command during a lesson. Its header states what it may
and may not do, and [../tests/test_progress.py](../tests/test_progress.py)
checks each of those limits.
