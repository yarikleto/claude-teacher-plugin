---
name: review
description: Run a short recall session with the student's review cards, one card at a time, spaced by how well they remembered. Use when cards are due, when the student asks to review, revise or practise recall, or wants a warm-up before new material.
user-invocable: false
---

# Review session

Requested topic: $ARGUMENTS

Saving and loading progress: in this turn, before you run the save helper or read any of this plugin's files, load the save-progress skill; it is what allows both. Follow `${CLAUDE_PLUGIN_ROOT}/references/saving-progress.md` (read it once per session). Session id: `${CLAUDE_SESSION_ID}`.

A review session is five minutes of recalling things just before they would be forgotten. It is practice, not a test: it never changes a topic's status.

## 1. Get the cards

Call `due-cards` with the folder's course and a `limit` of 10.

If no cards are due but the student wants to review, and `topics_without_cards` is not empty, offer to make cards for those topics: three to five cards per topic, each one question with a one- to three-sentence answer, starting with any open misunderstanding. Check facts you are unsure of, save them with `add-cards`, and begin.

If nothing is due and cards already exist, say when the next ones come up (`next_due`) and offer a quiz or new material instead.

## 2. One card at a time

1. Show the front only.
2. Wait for the student to answer from memory. A guess is better than a skip.
3. Show the back, and say in a sentence how their answer compares.
4. Ask how it felt, with `AskUserQuestion` (header `Recall`) and these four options:
   - **Again** — did not remember
   - **Hard** — remembered with effort
   - **Good** — remembered
   - **Easy** — instant
   If the tool is unavailable, ask in plain text.
5. Call `grade-card` with the card's `topic`, its `id` as `card`, and the grade in lowercase.

"Again" brings the card back tomorrow, "hard" keeps its interval, "good" doubles it and "easy" quadruples it.

If the same idea is missed twice, pause the cards and re-explain it a different way before going on.

## 3. Wrap up

Stop after the due cards, after about ten, or whenever the student says so. Give a two-line result: how many cards, how many were remembered, and when the next ones are due. Then return to what they wanted to do.
