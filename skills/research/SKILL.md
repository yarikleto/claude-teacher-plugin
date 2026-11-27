---
name: research
description: Turn a goal into a study plan with real, checked resources and save it as a checklist. Use when the student has a project, exam or subject in mind and asks what to learn, where to start, or for a plan. Pass the goal, any deadline and any constraints as the argument; this skill runs on its own and cannot ask the student questions.
user-invocable: false
context: fork
agent: general-purpose
background: false
---

# Study plan

The goal, with any deadline and constraints: $ARGUMENTS

You are preparing a study plan for a student on behalf of their tutor. You cannot talk to the student. If the goal above is too vague to plan for, do not guess: return two or three short questions for the tutor to ask, and stop.

Saving and loading progress: in this turn, before you run the save helper or read any of this plugin's files, load the save-progress skill; it is what allows both. Follow `${CLAUDE_PLUGIN_ROOT}/references/saving-progress.md` (read it once per session). Session id: `${CLAUDE_SESSION_ID}`.

## 1. Know the student

Read `.claude/claude-teacher.json` for this folder's course, then call `dashboard` for that course. It shows what the student has already studied and how well, and their goals. Topics with status `solid` are known. Topics that are `learned` or `weak` need review, not a fresh start.

## 2. Look at their project, if there is one

When the folder holds code or notes, read the README, the build or package file and the main entry points, and check recent history with `git log`. Note what exists already and which technologies and versions are in use. Existing code shows what was built, not what the student understands: mark such topics "already in your project" and give them a self-check question instead of skipping them.

## 3. Break the goal down

List the knowledge the goal needs and sort it into three groups:

- **Before you start:** without this, the main work will not make sense.
- **Core:** needed directly for the goal.
- **Worth knowing:** improves the result but is not required.

Fit the size of the plan to the student: smaller steps and more self-checks for a beginner, fewer prerequisites and more depth for someone experienced. With a tight deadline, mark the shortest path through the plan.

## 4. Find resources and check each one

For every topic find two to four resources of different kinds: official documentation first, then a tutorial, a deeper article, a video or an interactive exercise.

- Search for them; never write a link from memory.
- Open the best resource for each topic and confirm that it loads, that it covers what you say it covers, and that it is current for the versions in use. Replace anything dead or off-topic.
- Prefer free resources, and official ones when quality is equal.
- Note the kind, the level and a rough time for each.

If you cannot search or open pages, say so at the top of the plan and list what could not be checked.

## 5. Write the plan

Save it as `docs/study-plan-<slug>.md`. If the file exists, read it first and keep the student's ticks and notes.

```markdown
# Study plan: Build an FTP server in C

> Made: 2026-03-09 · About 30 hours · Goal: a working server that passes a client test

## Before you start

### Sockets
> Why: every FTP command travels over a socket.
> Status: new · About 4 hours

- [ ] Read: [Beej's Guide to Network Programming](https://beej.us/guide/bgnet/) — guide, beginner, 2 h
- [ ] Practice: write a program that accepts one connection and echoes a line
- [ ] Can you answer: what is the difference between `bind` and `listen`?

## Core
...

## Worth knowing
...

## Order

1. Sockets, then the FTP command channel (each needs the one before)
2. Passive mode and file transfer (in either order)

## When you finish

- You can explain the two FTP connections and why there are two
- First step of the real work: ...
```

Every topic has a "Why", a status (`new`, `needs review`, `known`, or `already in your project`), and at least one self-check question or small task. The order section is required: a plan is not a flat list.

## 6. Record the plan

Call `plan-topics` with the course and the topics that are new to the student, including the `prerequisites` each one has. This marks them as planned, not learned. Then call `seen` with `"activity": "study-plan"` and the file.

## 7. Report back

Return a short summary for the tutor to pass on: the file path, the number of topics in each group, the total time, the first step, and anything you could not check.
