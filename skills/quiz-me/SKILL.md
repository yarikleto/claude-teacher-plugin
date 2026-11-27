---
name: quiz-me
description: Quiz the student on topics they have already been taught, one question at a time, and record the result. Use when they ask to be quizzed, tested or checked, or when a topic is due for review and they agreed to review it. Not for material that has not been taught yet.
user-invocable: false
---

# Quiz

Requested topic: $ARGUMENTS

Saving and loading progress: in this turn, before you run the save helper or read any of this plugin's files, load the save-progress skill; it is what allows both. Follow `${CLAUDE_PLUGIN_ROOT}/references/saving-progress.md` (read it once per session). Session id: `${CLAUDE_SESSION_ID}`.

## 1. Choose the topic

- With a topic named: `find-topic` to get its record.
- Without one: call `status`. Take the most overdue topic in `due_for_review`, otherwise a topic from `weak`, otherwise a `learned` one from `studied`.
- Only topics with status `weak`, `learned` or `solid` can be quizzed. If nothing has been taught yet, say so kindly and offer to teach something instead.

## 2. Prepare the whole quiz first

Call `start-assessment` with `"kind": "quiz"` and keep its `id`. It also returns the topic's open misunderstandings and recent scores.

Then draft every question and its answer before asking the first one:

- 5 questions unless the student asked for another number; at most 10.
- Start with questions that test each open misunderstanding. Then cover the rest of the topic.
- Mix multiple choice (facts) with open questions (understanding). No trick questions: every question should teach something.
- If the folder holds the student's own project, ask about that code rather than textbook examples.
- Check any fact you are not sure of now, once, and keep the link. Do not search between questions; it breaks the flow.

## 3. Ask one question per message

**Multiple choice:** use the `AskUserQuestion` tool so the student can pick with the arrow keys. Exactly four options, the correct one in a different position each time, option descriptions that give nothing away, and the question number as the header (`Q3`). If the tool is unavailable, list the four options as text. If they choose "Other", treat what they type as an open answer.

**Open question:** plain text. Accept correct reasoning in imprecise words. If an answer is partly right, say which part.

After each answer:

- Say whether it was right, then explain in two or three sentences why the correct answer is correct. This is where the learning happens.
- After roughly one correct answer in three, ask "Why is that the right one?". A right answer with wrong reasoning is a misunderstanding: note what they said.
- Two right in a row: make the next question harder. Two wrong in a row: step back to the basics.
- Show the running score ("3 of 4").

The student sets the pace. Stop when they say stop.

## 4. Finish and record

When the last question is answered, call `finish-assessment` with the `id`, the `questions` (each with `question`, `student_answer`, `correct_answer` and `correct`), any `misconceptions` in the student's own words with the correction, the ids of earlier ones they have now clearly overcome as `resolved`, and `depth_shown` if they applied the idea (`working`) or explained the reasoning and handled an edge case (`deep`).

If they stopped before the end, do not call `finish-assessment`: the attempt stays unfinished and changes nothing. Tell them how the answered questions went.

Then show a short result from the helper's answer:

```
Quiz: Recursion — 4 of 5 (80%)
Strong: base cases, tracing calls
Review: stack depth
Next review: 12 March
```

Offer one next step in plain words: a diagram for something they found hard to picture, a practice exercise for something they know but have not used, or the next topic.
