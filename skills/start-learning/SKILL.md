---
name: start-learning
description: Set up or refresh a learning folder. Use when the person says they want to learn, study, practise, be taught or prepare for an exam and this folder is not yet a learning folder, when they want to change what they study here or their preferences, or when the session notes say the folder was set up by an earlier version. None of this plugin's skills can be typed as a slash command: never tell the person to type one; when they ask for something a skill covers, use the skill yourself.
user-invocable: false
---

# Start learning

What the student asked for: $ARGUMENTS

Saving and loading progress: in this turn, before you run the save helper or read any of this plugin's files, load the save-progress skill; it is what allows both. Follow `${CLAUDE_PLUGIN_ROOT}/references/saving-progress.md` (read it once per session). Session id: `${CLAUDE_SESSION_ID}`.

Setup should take one or two short exchanges and then get out of the way. The student came to learn, not to configure.

## 1. Look before changing anything

Read `.claude/claude-teacher.json` and `.claude/settings.local.json` if they exist, and ask the helper for `status`.

- **Marker has `"schema_version": 2` and progress exists:** the folder is ready. Change only what the student asked to change, then go on teaching.
- **A marker without version 2, a `<!-- claude-teacher:start -->` block in `CLAUDE.md`, or `memory/knowledge_gaps.md`:** this folder was set up by an earlier version. Read `${CLAUDE_SKILL_DIR}/references/upgrading.md` and follow it instead of steps 2–4. All saved progress stays.
- **Progress exists but this folder has no marker:** a returning student starting a new course. Greet them, skip questions they have already answered, and continue at step 2 for the new topic.
- **Nothing exists:** a new student. Continue at step 2.

If a file is not valid JSON, leave it as it is and tell the student which file needs attention before going further.

## 2. Ask only what is missing

One question at a time, and only if the student has not already said:

1. What would you like to learn or build?
2. Have you tried it before, or are you starting from scratch?

"Not sure" is a fine answer: pick a gentle first step. Do not ask for their age, and do not run a questionnaire. Name, interests, goals and preferred teaching style are welcome whenever the student offers them; record only what they actually said.

Choose a learning type from what they told you: `project` (building something), `subject` (studying a field), `exam-prep` (an exam, interview or certification), or `mixed` when it is unclear.

## 3. Say what will be saved, then save it

Before the first save, tell the student in one or two plain sentences:

- their progress is kept in a folder on this computer (give the `folder` from `status`), and nothing is sent anywhere;
- Claude Code will ask them once whether the tutor may use its save tool (the skill "teacher:save-progress"); choosing "don't ask again" means they won't be asked again in this folder;
- Claude Code will also ask before setup writes its two small files in this folder.

Then call `setup` with the profile details they offered and the course: a short slug (`python`, `personal-finance`), the title in their words, and their starting point. Do not add permission rules to any settings file yourself; the student's own answer to Claude Code's prompt is the only approval.

## 4. Mark this folder

Write `.claude/claude-teacher.json`, keeping any fields already there and the original `initialized` date:

```json
{
  "schema_version": 2,
  "enabled": true,
  "learning_type": "subject",
  "topic": "Python basics",
  "course": "python",
  "initialized": "YYYY-MM-DD"
}
```

Set `"outputStyle": "teacher:Tutor"` in `.claude/settings.local.json`, creating the file if needed and keeping every other setting. If that file already names a different output style, ask before replacing it.

These are the only two project files setup writes. Do not add anything to `CLAUDE.md`, do not add hooks, and do not touch `.claude/settings.json`.

## 5. Begin

The Tutor style may only take effect from the next message, so read `${CLAUDE_PLUGIN_ROOT}/output-styles/tutor.md` now and follow it for the rest of this session.

Confirm in a sentence what you will learn together and that they can say "save this" or "I'm done for today" at any time. Leave out file lists and technical detail unless they ask. Then start the first step of the first lesson.

If a write was refused or failed, say so plainly; never claim the folder is set up or progress is saved when it is not.

To pause teaching in a folder later, set `"enabled": false` in the marker. To stop for good, remove the marker and the `outputStyle` line.
