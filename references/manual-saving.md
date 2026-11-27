# Saving by hand

Use this only when `python3` cannot run, so `scripts/progress.py` is unavailable. The rules in `saving-progress.md` about what counts as evidence still apply. Do not ask the student to install anything.

## Where

The progress folder is the value of `CLAUDE_TEACHER_DB` when it is set to an absolute path, otherwise `.local/share/claude-education` in the student's home folder. Use the resolved absolute path with the file tools. Never store student data inside the plugin's own folder; updates replace it.

```
student.json                      profile
dashboard.json                    overview rebuilt from the records below
topics/<slug>.json                one studied or planned topic
quizzes/<date>_<slug>_<id>.json   one quiz, challenge or teach-back
cards/<slug>.json                 review cards for a topic
sessions/<date>.jsonl             one line per event
```

A slug is lowercase ASCII letters and digits separated by hyphens, with no slash or dot.

## How

- Read the latest version of a file immediately before changing it. Keep every field you do not understand, and all history: `first_seen`, earlier scores, notes, misconceptions.
- If a file is not valid JSON, leave it exactly as it is and tell the student which file needs attention. Never replace a broken file with a fresh one.
- Before changing a file, copy it to `backups/<today>/` with the same relative path, unless that copy already exists.
- Write the complete new content in one step. Do not delete any record.
- Give each quiz, challenge or teach-back one id when it starts and keep it until it ends. Apply a finished assessment to the topic once; if its record already says `"completed": true`, change nothing.
- Each session-log line carries an `event_id`. Do not append a line whose `event_id` is already in today's file.
- Dates are calendar dates written `YYYY-MM-DD`. Add whole days; do not divide timestamps.
- Say a save succeeded only after the write succeeded. If a write is refused or fails, tell the student briefly and stop retrying.

## Topic record

```json
{
  "name": "Recursion",
  "slug": "recursion",
  "course": "python",
  "status": "learned",
  "depth": "surface",
  "explain_level": 3,
  "first_seen": "2026-03-09",
  "last_seen": "2026-03-09",
  "last_reviewed": null,
  "next_review": "2026-03-10",
  "review_interval_days": 1,
  "quiz_scores": [],
  "misconceptions": [],
  "aliases": [],
  "prerequisites": [],
  "related_topics": []
}
```

`status` is `new` (planned, not taught), `weak`, `learned` or `solid`. `depth` is `surface`, `working` or `deep`. A planned topic has `null` dates and is never quizzed or reviewed.

## Review schedule

After a finished assessment: a score of 80% or more doubles `review_interval_days`; under 50% sets it to 1 and the status to `weak`; anything between keeps it. Set `last_reviewed` to today and `next_review` to today plus the interval. Raise the status by one step at most on a score of 80% or more (`weak` to `learned`, `learned` to `solid`), and not to `solid` while a misconception is unresolved.
