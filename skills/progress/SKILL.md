---
name: progress
description: Show the student what they know, what is weak, what is due for review, open misunderstandings and progress toward their goals. Use when they ask how they are doing, what they have learned, what to review, or what to do next.
user-invocable: false
---

# Progress

Saving and loading progress: in this turn, before you run the save helper or read any of this plugin's files, load the save-progress skill; it is what allows both. Follow `${CLAUDE_PLUGIN_ROOT}/references/saving-progress.md` (read it once per session). Session id: `${CLAUDE_SESSION_ID}`.

Call `dashboard` with this folder's course. Leave the course out when the student asks about everything they study.

If nothing has been saved yet, say so in a sentence and offer to start a first lesson.

Otherwise show a compact overview in a `text` block. Include only the sections that have content, in this order:

```text
YOUR PROGRESS — Python basics

  12 topics · 5 quizzes · average 74%

  Solid    ██████░░░░░░░░░░░░░░  3
  Learned  ██████████████░░░░░░  7
  Weak     ████░░░░░░░░░░░░░░░░  2

DUE FOR REVIEW
  · Recursion — 3 days overdue
  · Loops — due today
  · 4 review cards waiting

WEAK
  · List slicing — last score 40%

STILL UNCLEAR
  · Recursion: "the base case runs first"

GOALS
  · Pass the interview on 15 June — 88 days away

NEXT STEP
  Review recursion, then clear up the base-case idea.
```

Rules:

- Bars are 20 characters wide and show each status as a share of studied topics. Planned topics that have not been taught are listed separately as "Planned", never counted as studied. With no studied topics, show no bars.
- "Due" means `days_overdue` is zero or more. List the most overdue first.
- Sort weak topics by their last score, lowest first.
- "Still unclear" quotes the student's own words from each open misunderstanding.
- For a goal with a date, give the days remaining.
- End with one concrete next step, phrased as a suggestion. When everything is solid and nothing is due, congratulate them and suggest going deeper or starting something new.
