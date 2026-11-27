# Saving and loading progress

Read this once per session. It applies to every teaching skill.

## The helper

All reads and writes of the student's progress go through one plain Python file, `scripts/progress.py` in this plugin. It only touches the student's progress folder, copies a file to `backups/` before changing it, and never deletes records.

**In every turn that saves, load the save-progress skill first.** That skill is the only thing that allows the save command, and its permission lasts for one turn. Without it, Claude Code asks the student to approve a raw `python3` command and offers to allow every `python3` command from then on, which is far more than the tutor needs.

Run the helper with the Bash tool, in exactly this shape: the operation, then the request as one single-quoted JSON argument.

```bash
python3 -I -B "<full path>/scripts/progress.py" taught '{"session": "<session id>", "name": "Recursion", "course": "python", "explain_level": 3}'
```

- Write an apostrophe inside the request as `'\''` (for example `"Ohm'\''s law"`). Never chain another command onto this one, and never send the request on standard input: either way the command no longer matches the permission and the student gets an approval prompt.
- The answer is one JSON object. `"ok": true` means the save happened; an extra `"warnings"` list is for your information only. `"ok": false` comes with an `"error"` and means nothing was changed: fix the request, or tell the student plainly what could not be saved. The one exception says so in its error ("Saving stopped part-way") and names what was written.
- "Another save to this progress folder is still running" means another save, possibly from a second Claude Code session, held the folder for ten seconds. Send the same request once more.
- Put names, answers and notes only inside the JSON. Never paste them into the command line outside it.
- Add `--dry-run` after the request to see what would be written without writing it.
- While the helper works, do not edit the progress files with other tools.
- If `python3` is missing or will not run, read `manual-saving.md` beside this file and save by hand. Do not ask the student to install anything.

## Only in learning folders

Progress is saved for folders the student set up for learning: those with `.claude/claude-teacher.json` (or, from early versions, `memory/knowledge_gaps.md`). Anywhere else, help with what was asked and save nothing, neither progress nor files in `docs/`, unless the person asks you to.

## Course and session

A learning folder holds `.claude/claude-teacher.json`. Its `course` value (a short slug such as `python`) scopes reviews and progress to what is studied in this folder; send it as `"course"`, exactly as it appears there. Folders set up before version 2.0 have no `course`: leave the field out entirely and every topic is included. Never send a placeholder or a guess; the helper refuses a course id that is not a plain slug. Send the session id the skill gave you as `"session"`.

## Operations

| Operation | When | Request fields |
| --- | --- | --- |
| `status` | Start of a lesson, or to choose a topic to practise | `course`. Answers with `studied` (taught topics, up to 200: slug, name, status, depth, days overdue), `due_for_review`, `weak`, `cards_due` and `folder` |
| `setup` | First lesson, or when the student shares a preference | `profile` (any of `name`, `known_subjects`, `learning_style`, `frustrations`, `goals`, `interests`, `teacher_persona`), `course` (`slug`, `title`, `starting_point`), `session`, `project` |
| `find-topic` | Before saving under a new topic name | `query`, `course` |
| `taught` | After a real explanation of a topic | `name`, `course`, `session`; optional `slug`, `explain_level` (1–5), `aliases`, `prerequisites`, `related_topics`, `notes` |
| `plan-topics` | Topics listed in a plan but not yet taught | `course`, `session`, `topics` (each `name`; optional `slug`, `prerequisites`, `related_topics`). Topics already saved are listed under `already_saved` and left alone |
| `start-assessment` | A quiz, challenge or teach-back begins | `topic` (slug), `kind` (`quiz`, `challenge`, `teach-back`), `session` |
| `finish-assessment` | It ends | `id` from the start, then `questions` (each with `question`, `student_answer`, `correct_answer`, `correct`) or `score` (0–100) or `result` (`passed`, `partial`, `failed`); optional `misconceptions` (each `said`, `correction`), `resolved` (ids), `depth_shown` (`working`, `deep`), `notes` |
| `misconception` | A misunderstanding shows up, or is cleared, outside an assessment | `topic`, `add` (each `said`, `correction`), `resolve` (ids) |
| `seen` | A diagram, demo, comparison or card export was made | `topics` (slugs), `activity`, `file`, `session` |
| `add-cards` | Review cards are created | `topic`, `cards` (each `front`, `back`) |
| `due-cards` | A review session starts | `course`, `limit`. Answers with the due `cards`, `next_due` (the next date a card comes up) and `topics_without_cards` |
| `grade-card` | The student grades their own recall | `topic`, `card` (id), `grade` (`again`, `hard`, `good`, `easy`) |
| `dashboard` | The student asks how they are doing | `course`. Quiz totals and the average cover this course only |
| `end-session` | The student ends the lesson | `session`, `course`, `summary`, `next_time` |
| `archive` | The student confirmed a reset | `confirm_path` (the exact progress folder) |

## What counts as evidence

- **Taught** means the student received a real explanation. Listing a topic in a plan, or mentioning it in passing, does not count; use `plan-topics` for planned topics.
- **A first explanation is new learning. Record it with `taught` in the same turn.** It marks the topic `learned` at `surface` depth and schedules the first review for tomorrow. Explaining it again later only notes that it was seen.
- **Only a finished assessment moves the review schedule.** Reading, diagrams, demos, comparisons and card exports use `seen` and never shift a review date.
- An assessment that stops early is left unfinished. It changes no schedule.
- The helper applies each assessment once: 80% or more doubles the review interval, under 50% resets it to one day and marks the topic weak, anything between keeps it. Status rises one step at most, and never to `solid` while a misunderstanding is open.
- `depth_shown` is your judgement of what the student demonstrated: `working` when they applied the idea correctly, `deep` when they explained the reasoning and handled an edge case. Seeing an answer is not evidence.
- A misconception records what the student actually said and the correction. Showing an explanation does not resolve it; a later correct answer does. Tool, network or setup failures are never the student's misconceptions.
- To resolve one, send the `id` that `open_misconceptions` shows for it. Misunderstandings saved before version 2.0 have ids such as `legacy-0`; use them the same way. Never send `null` or an id you made up.
- Only assess material that was taught. Work already in the folder is not proof that the student understands it.

## Topic names

Use `find-topic` before saving under a name you have not used in this session. If it returns an exact match, use that slug. If it returns similar topics, decide whether this is the same idea under another name (reuse the slug and send the new name in `aliases`) or a different topic. A name without Latin letters needs an explicit lowercase ASCII `slug`.

## Saving quietly

Save in the same turn the evidence appears, then carry on teaching. Do not announce routine saves, and never write a message whose only content is that there was nothing to save. Mention saving only when the student asked for it or when a save failed.

## Other files

Notes, diagrams, demos, plans and card exports go in the learning folder's `docs/` directory (create it when first needed). Read an existing file before changing it and keep the student's own edits. The progress folder's location is the student's to know: say where it is when they ask.
