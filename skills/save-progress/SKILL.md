---
name: save-progress
description: Load this in any turn before running the teacher plugin's save helper or reading the plugin's own files; it is what allows exactly those two things. Also use it when the student says "save this" or asks whether their progress is saved, and whenever learning happened in the conversation that is not recorded yet.
user-invocable: false
allowed-tools: Bash(python3 -I -B "${CLAUDE_PLUGIN_ROOT}/scripts/progress.py" *) Read(/${CLAUDE_PLUGIN_ROOT}/**)
---

# Save progress

For the rest of this turn you may, without asking the student:

- run the save helper, always in exactly this shape, with the request as one single-quoted JSON argument (write an apostrophe inside it as `'\''`):

  ```bash
  python3 -I -B "${CLAUDE_PLUGIN_ROOT}/scripts/progress.py" OPERATION '{"session": "${CLAUDE_SESSION_ID}", ...}'
  ```

- read files inside `${CLAUDE_PLUGIN_ROOT}`.

Nothing else is allowed by this skill. This permission ends with the turn: load this skill again in any later turn that saves. Never chain another command onto the save command, and never send the request on standard input.

The rules for every operation and for what counts as learning are in `${CLAUDE_PLUGIN_ROOT}/references/saving-progress.md`. Read them once per session.

## When the student asks to save

Go through the conversation since the last save and record each thing once: a topic explained for the first time (`taught`), a finished quiz, challenge or teach-back (`finish-assessment` with the id from its start), a misunderstanding found or cleared (`misconception`), a preference they shared (`setup` with that `profile` field), a diagram, demo or comparison (`seen`). Repeats are harmless: the helper never moves a review date twice.

Confirm in one line what was saved, for example "Saved: recursion and your quiz result (4 of 5)." If nothing new had happened, say their progress is already up to date. If a save fails, say plainly what could not be saved; do not retry in a loop.

When you are saving on your own initiative, say nothing about it and carry on.
