# Refreshing a folder set up by an earlier version

Earlier versions wrote more into a learning folder than version 2 needs. This refresh brings the folder up to date. It never touches saved progress, and it changes nothing outside what earlier versions of this plugin wrote.

Tell the student what you are about to do in a sentence or two and get a yes before changing files. If they say no, leave everything as it is: the folder keeps working.

## 1. Progress

Call `setup` with a course for this folder (a short slug and the title from the old marker's `topic`, or from what the student says they study here). On its first write the helper copies the whole progress folder to `backups/before-2.0` and then carries every existing record forward unchanged. Topics saved before courses existed belong to every course.

## 2. Marker

Update `.claude/claude-teacher.json` to `"schema_version": 2` and add `"course"`. Keep `initialized`, `learning_type`, `topic`, `enabled` and any other field as they are. If the folder only has `memory/knowledge_gaps.md`, create the marker and leave that file in place.

## 3. Teaching style

Set `"outputStyle": "teacher:Tutor"` in `.claude/settings.local.json`, keeping every other setting. If that file already names a different output style, ask before replacing it. Earlier versions put `"outputStyle": "Explanatory"` in `.claude/settings.json`; leave that file alone, because the local setting takes precedence.

## 4. The old instruction block in CLAUDE.md

Earlier versions kept the teaching instructions between these two lines in the project's `CLAUDE.md`:

```
<!-- claude-teacher:start -->
...
<!-- claude-teacher:end -->
```

Those instructions now ship with the plugin, and the old block lists commands that no longer exist. Look for the block in both `CLAUDE.md` and `.claude/CLAUDE.md`; earlier versions could have written it to either. Remove the block, including its two marker lines, and nothing else.

- Remove it only when exactly one start line and one end line exist, in that order. If the markers are missing, repeated or out of order, change nothing and tell the student.
- Keep everything outside the block byte for byte, except that if removing it leaves two blank lines in a row, one of them may go. If the file is empty afterwards, leave the empty file.
- Very old folders have teaching instructions with no markers. Do not guess which lines are ours: leave the file and mention it.

## 5. Hooks written by 1.8.0 or earlier

Those versions added a `hooks` section to `.claude/settings.json` that points into an old copy of the plugin. Look at each handler. Remove one only when its command or arguments clearly point into this plugin's folder and name one of these files:

- `session-start-load-db.sh`
- `inject-teach-context.sh`
- `stop-save-progress.sh`
- `post-code-review.sh`
- `post-quiz-motivate.sh`

Keep every other handler, group and setting. Remove a group or event only if removing our handlers left it empty. Never remove the whole `hooks` section. Leave anything ambiguous and mention it.

## 6. Carry on

Say in one sentence that the folder is up to date and their progress is intact, mention anything you left for them to look at, then continue with what they came to do. They no longer need commands: asking in plain words is enough.
