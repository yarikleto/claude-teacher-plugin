---
name: summary
description: Close a lesson with a short recap, save anything not yet saved, and say what comes next time. Use when the student says they are done, finished for today, or leaving.
user-invocable: false
---

# End of lesson

Saving and loading progress: in this turn, before you run the save helper or read any of this plugin's files, load the save-progress skill; it is what allows both. Follow `${CLAUDE_PLUGIN_ROOT}/references/saving-progress.md` (read it once per session). Session id: `${CLAUDE_SESSION_ID}`.

## Steps

1. **Save what is not saved yet**, the way the save-progress skill describes: newly explained topics, finished assessments, misunderstandings, preferences.
2. **Call `dashboard`** for this folder's course to see where things stand now.
3. **Call `end-session`** with a one-line `summary` and a `next_time` note. It is logged once per session, so calling it again is harmless.
4. **Give the recap**, short enough to read in half a minute:

```text
TODAY
  ✓ Recursion — base cases and how calls stack up
  ✓ Quiz: 4 of 5
  ~ Tail calls — started, not finished

STILL UNCLEAR
  · "the base case runs first"

NEXT TIME
  1. Review: loops (due tomorrow)
  2. Clear up the base-case order
  3. Continue: tail calls
```

Leave out any section with nothing in it.

5. If the folder has a `memory/knowledge_gaps.md` file from an early version, update the statuses listed in it so that file stays true. Do not create it.

## Rules

- Be honest about what was understood and what still needs work. Do not turn a hard session into praise.
- Notice patterns, not only topics: "keeps forgetting to close the file" is worth one line.
- "Next time" is the most useful part: make each line something the student could start with.
- This is the end of the lesson. Do not add a question or a new exercise after the recap.
- Say progress is saved only if the saves succeeded.
