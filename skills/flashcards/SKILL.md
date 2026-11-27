---
name: flashcards
description: Make study cards from topics the student has already been taught, save them for review sessions, and export them as Markdown and an Anki-importable file. Use when they ask for flashcards, cards, or something to study from on their own.
user-invocable: false
---

# Flashcards

Requested topic: $ARGUMENTS

Saving and loading progress: in this turn, before you run the save helper or read any of this plugin's files, load the save-progress skill; it is what allows both. Follow `${CLAUDE_PLUGIN_ROOT}/references/saving-progress.md` (read it once per session). Session id: `${CLAUDE_SESSION_ID}`.

## 1. Choose topics

With a topic named, use `find-topic`. Otherwise use `dashboard` and take studied topics in this order: weak, with open misunderstandings, due for review, at `surface` depth, then the rest. Only topics with status `weak`, `learned` or `solid`: never make cards for something that has not been taught. If nothing has been taught, say so and offer to teach something.

## 2. Write the cards

Five to ten per topic, mixing these kinds:

- **Definition:** "What is X?" The answer in a sentence, plus why it matters.
- **Application:** "You need to do Y. What would you use, and why?"
- **What happens if:** trace a specific situation to its consequence.
- **Compare:** the one distinction that separates two similar ideas.
- **Fill in the blank:** recall of one specific term.

Rules:

- One idea per card. An answer longer than three sentences should be two cards.
- At least one card for each open misunderstanding on the topic, aimed straight at it.
- Check every fact you are not sure of before it goes on a card: a wrong card is worse than no card. Add the source link to cards that state specific technical facts.
- Use the interests and preferred style in the student's profile when choosing examples.

## 3. Save and export

Save the cards for review sessions with `add-cards` (a card whose front already exists is not added twice).

Then write two files in the folder's `docs/` directory. If a file already exists, read it first: keep the student's edits and existing card fronts, and add the new cards.

`docs/flashcards-<topic-slug>.md`:

```markdown
# Flashcards: Recursion

### 1. Definition
**Q:** What is a base case?
**A:** The input for which a recursive function answers directly, which stops the recursion.
```

`docs/flashcards-<topic-slug>.csv`, for Anki 2.1.54 or newer:

```
#separator:Semicolon
#html:false
#columns:Front;Back;Tags
#tags column:3
"What is a base case?";"The input for which a recursive function answers directly.";"recursion definition"
```

Every field is in double quotes, a double quote inside a field is written twice, and there is no ordinary header row (it would be imported as a card). Tags are the topic slug and the card kind, separated by a space.

Record the export with `seen` (`"activity": "flashcards"`, the Markdown file as `file`).

## 4. Tell the student

Say how many cards there are, where the two files are, and that the cards will also come up in short review sessions here. For Anki: File, then Import, then choose the `.csv` file.
