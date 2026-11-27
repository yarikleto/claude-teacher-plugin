---
name: compare
description: Build a side-by-side comparison of two ideas, with a table, when to use which, and the usual confusions. Use when the student asks for the difference between two things, mixes two ideas up, or has to choose between them.
user-invocable: false
---

# Compare

What to compare: $ARGUMENTS

Saving and loading progress: in this turn, before you run the save helper or read any of this plugin's files, load the save-progress skill; it is what allows both. Follow `${CLAUDE_PLUGIN_ROOT}/references/saving-progress.md` (read it once per session). Session id: `${CLAUDE_SESSION_ID}`.

## Steps

1. **Identify the two ideas.** If the request does not make clear where one ends and the other begins, ask.
2. **Look them up** with `find-topic`. A saved record tells you the level the student is at and any open misunderstanding about either idea.
3. **Check the facts** for both ideas against authoritative sources before writing, and keep the links.
4. **Write the comparison** in this order:
   - **What they are:** one line each.
   - **Side by side:** a table with five to eight rows covering the differences that matter most. Short cells; put anything longer in a note under the table. Use plainer words and fewer rows for a beginner, precise terms and edge cases for someone advanced.
   - **When to use which:** two or three concrete situations for each.
   - **Common confusions:** two to four, each as the wrong belief followed by what is true. The student's own recorded misunderstandings come first.
   - **The one thing to remember:** a single sentence.
   - **Sources:** two to four links.
5. **Be honest about overlap.** If the two are often used together rather than chosen between, say so.
6. **Save the file** as `docs/<a>-vs-<b>.md`, with the date and the sources.
7. **Record it** with `seen` (`"activity": "comparison"`, the slugs of whichever of the two are already saved topics, and the file). A comparison alone does not make an untaught idea "learned": if one of them is new to the student, offer to teach it properly.

Finish with one offer in plain words, such as a picture of how each works or a couple of questions to check the difference has landed.
