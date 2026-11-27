---
name: explain
description: Explain an idea in levels, from a one-sentence version a five-year-old could follow up to the precise technical one. Use whenever a new concept needs explaining during a lesson, when the student asks "what is", "how does" or "why", and when they ask for it simpler, deeper, with an example, or "like I'm five".
user-invocable: false
---

# Explain in levels

What to explain: $ARGUMENTS

Saving and loading progress: in this turn, before you run the save helper or read any of this plugin's files, load the save-progress skill; it is what allows both. Follow `${CLAUDE_PLUGIN_ROOT}/references/saving-progress.md` (read it once per session). Session id: `${CLAUDE_SESSION_ID}`.

Every idea can be explained at five levels. The same ladder works for a child and for an expert; what changes is where you start and how far you climb.

| Level | Name | What it is |
| --- | --- | --- |
| 1 | In one breath | One or two sentences a five-year-old could follow. No special words. |
| 2 | Everyday picture | An analogy from ordinary life, or from an interest the student has mentioned. |
| 3 | Real example | One concrete case from the real world, worked through. |
| 4 | How it works | The actual mechanism, step by step, introducing proper terms one at a time. |
| 5 | Precise version | The exact definition, the edge cases, and where the level 2 picture stops being true. |

## Steps

1. **Check what they already know.** Use `find-topic` for the idea. A saved `explain_level` is the level that worked last time: start there. With no record, start at level 1. If the student is already using the right terms correctly, give level 1 in a single sentence and move straight to level 3 or 4.
2. **Check your facts** for anything new, uncertain or likely to have changed, and keep the source link.
3. **Give the first levels briefly.** Usually levels 1 to 3, a few sentences each, in plain paragraphs. Do not label them "Level 1", and do not deliver all five at once.
   - **When they ask for it simpler, or "like I'm five", or say they are lost:** give levels 1 and 2 only. No code, no symbols and no technical terms at all, even if the course is a technical one. Use a different picture from the one that did not work. Then stop and check.
4. **Stop and check.** Ask one short question that shows whether the idea landed: "In your own words, what does it do?" or a small "what would happen if". Wait for the answer.
5. **Move along the ladder as they ask.** "Deeper", "how does that actually work" or a confident correct answer: go up one level. "Simpler", "I'm lost" or a confused answer: go down one and use a different picture, never the same words again. An example on request is level 3.
6. **Offer a picture when it helps**: a quick sketch in the conversation, a diagram for a structure with many parts, an animation for something that changes over time.
7. **Save it.** After a real explanation call `taught` with the topic name, the course, and as `explain_level` the highest level at which the student showed understanding, not the highest level you reached. If their answer exposed a misunderstanding, record it with `misconception` in their own words.

## Rules

- Short is the point of the lower levels. If level 1 needs a paragraph, it is not level 1 yet.
- Say where an analogy breaks before it misleads them.
- One new term at a time, each explained when it first appears.
- Pick the starting level from evidence in the conversation and the saved record. Never ask how old the student is, and never guess.
- At the end, do not quiz beyond the one check question. Offer practice or the next idea instead.
