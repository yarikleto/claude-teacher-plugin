---
name: challenge
description: Give the student one short hands-on exercise on a topic they have been taught, wait for their attempt, then evaluate it and record the result. Use when they ask for practice, an exercise or a task, or when an idea they understand in words needs applying.
user-invocable: false
---

# Challenge

Requested topic: $ARGUMENTS

Saving and loading progress: in this turn, before you run the save helper or read any of this plugin's files, load the save-progress skill; it is what allows both. Follow `${CLAUDE_PLUGIN_ROOT}/references/saving-progress.md` (read it once per session). Session id: `${CLAUDE_SESSION_ID}`.

## 1. Choose the topic

- With a topic named: `find-topic`.
- Without one: call `status` and choose from `studied`. Prefer a topic still at `surface` depth (explained but never used), then a weak one, then a learned one.
- Only taught topics. If nothing has been taught yet, say so and offer to teach something first.

## 2. Set one challenge

Call `start-assessment` with `"kind": "challenge"` and keep its `id`. If the topic has an open misunderstanding, design the exercise so that the misunderstanding would lead to the wrong result.

Match the form to the folder's `learning_type` in `.claude/claude-teacher.json`:

- **project:** a small piece of code to write, with the expected input and output.
- **subject** or **mixed:** a realistic situation with a decision to make and justify.
- **exam-prep:** a question in the exam's own style: explain, trace, calculate or prove.

If you give an expected result, work it out step by step first, following your own instructions in order. A wrong expected output teaches the wrong thing.

State it clearly, with the difficulty and a rough time (5 to 10 minutes):

```
Challenge (medium, about 5 minutes)
You have $500 a month to invest. Split it between an index fund, bonds and
cash, and say why.
```

When the answer is a choice between a few options, use `AskUserQuestion` with exactly four neutral options. When the student must write, draw or work through steps, use plain text.

## 3. Wait

Do not give the answer. Offer a hint only when they ask or are clearly stuck, and give one hint at a time. When they say they have written something in a file, read it before judging it.

## 4. Evaluate and record

- **Correct:** say what works and why, and name the good thinking you saw.
- **Partly correct:** credit the right part, then show what is missing.
- **Wrong:** find out what they were thinking, explain it another way, and offer a simpler version.

Check any fact you rely on that you are not sure of.

Call `finish-assessment` with the `id` and a `result` of `passed`, `partial` or `failed`. Add `depth_shown`: `working` when they applied the idea correctly, `deep` when they also explained their reasoning and dealt with an edge case. Add any `misconceptions` in their own words, and `resolved` ids for earlier ones this attempt clearly overcame.

If they abandon the challenge, leave it unfinished; nothing changes.

Finish by asking whether they want another one or would rather move on.
