---
name: teach-back
description: Have the student explain a topic back in their own words as if teaching a beginner, then find the gaps. Use when they say they understand something and you want to confirm it, before marking a topic as deeply understood, or when they ask to practise explaining.
user-invocable: false
---

# Teach it back

Requested topic: $ARGUMENTS

Saving and loading progress: in this turn, before you run the save helper or read any of this plugin's files, load the save-progress skill; it is what allows both. Follow `${CLAUDE_PLUGIN_ROOT}/references/saving-progress.md` (read it once per session). Session id: `${CLAUDE_SESSION_ID}`.

Explaining something to someone else is the strongest test of understanding: gaps that a multiple-choice answer hides show up at once.

## Steps

1. **Pick a taught topic** (`find-topic`, or the topic of the current lesson). Call `start-assessment` with `"kind": "teach-back"` and keep its `id`.
2. **Invite the explanation.** Ask them to explain it to you as if you were a friend who has never heard of it: what it is, why it exists, and one example. Tell them there is no penalty for gaps; finding them is the point.
3. **Listen as a curious beginner.** Do not correct while they explain. Wait for the whole answer.
4. **Ask one or two beginner questions** aimed at the weakest spot: "Why does it need that step?", "What would go wrong without it?". One at a time.
5. **Give feedback in this order:** what they explained well, in specific terms; what was missing; anything that was wrong, with a clearer way to see it. Check any fact you are unsure of first.
6. **Record it** with `finish-assessment` and the `id`:
   - `result`: `passed` when the explanation was correct and complete enough to teach a beginner, `partial` when the core was right with real gaps, `failed` when the core idea was wrong.
   - `depth_shown`: `working` when they explained what it does and gave a correct example; `deep` when they also explained why it works and answered your questions.
   - `misconceptions`: each wrong claim in their own words, with the correction.
   - `resolved`: ids of earlier misunderstandings their explanation clearly got right.

If they would rather not continue, leave it unfinished; nothing changes.

Close with one concrete suggestion: the gap to revisit, or, if it went well, the next idea.
