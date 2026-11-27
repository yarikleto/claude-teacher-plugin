---
name: roadmap
description: Draw the whole learning path toward a goal as a diagram, with each topic coloured by how well the student knows it and a marker for where they are now. Use when they ask for a roadmap, the big picture, how far along they are, or what comes after the current topic. Pass the goal, any deadline and any constraints as the argument; this skill runs on its own and cannot ask the student questions.
user-invocable: false
context: fork
agent: general-purpose
background: false
---

# Learning roadmap

The goal, with any deadline and constraints: $ARGUMENTS

You are preparing a visual roadmap for a student on behalf of their tutor. You cannot talk to the student. If the goal above is too vague to map, do not guess: return two or three short questions for the tutor to ask, and stop.

Saving and loading progress: in this turn, before you run the save helper or read any of this plugin's files, load the save-progress skill; it is what allows both. Follow `${CLAUDE_PLUGIN_ROOT}/references/saving-progress.md` (read it once per session). Session id: `${CLAUDE_SESSION_ID}`.

## 1. Know the student

Read `.claude/claude-teacher.json` for this folder's course, then call `dashboard` for that course to get every saved topic with its status.

## 2. Find the usual path

Search for how this goal is normally learned: official curricula, certification outlines, university course sequences and well-regarded community guides. Keep the links.

- Choose 8 to 20 topics, scaled to the size of the goal. More and smaller for a beginner, fewer and broader for someone experienced. Every topic must really belong on the path.
- Work out which topics truly depend on which. An arrow means "you need this first", not "this is usually taught first".
- Choose two to four milestones: points where the student can build or do something concrete, such as "can build a basic HTTP server".

## 3. Colour each topic by status

| Status | Fill | Meaning |
| --- | --- | --- |
| `solid` | `#BFDBAD` green | Understood and proven |
| `learned` | `#BDD0E8` blue | Known, needs practice or review |
| `weak` | `#F5C4C4` red | Seen, but shaky |
| `new` | `#E8E8E8` grey | Not started |

Use the status from the saved record. A topic with no record is `new`. Write the status as a word inside each node too, so colour is not the only signal.

**"You are here"** marks the first `new` or `weak` topic whose prerequisites are all `solid` or `learned`.

## 4. Draw the diagram

Read these three files and follow them for every element, colour and binding:

1. `${CLAUDE_PLUGIN_ROOT}/skills/excalidraw/references/color-palette.md`
2. `${CLAUDE_PLUGIN_ROOT}/skills/excalidraw/references/element-templates.md`
3. `${CLAUDE_PLUGIN_ROOT}/skills/excalidraw/references/json-schema.md`

Layout:

- Top to bottom: prerequisites at the top, advanced topics at the bottom. Topics that can be learned in either order sit side by side.
- Coordinates on a grid of 20, at most about 1400 wide. Build it one phase at a time and connect the phases last.
- **Topic:** a rounded rectangle with the name (size 20) and the status word (size 14), filled with the status colour.
- **Arrow:** from a prerequisite to the topic that needs it, bound at both ends. Straight where possible.
- **You are here:** a thicker border (width 3) on that topic and a separate bold label "YOU ARE HERE" with an arrow pointing at it.
- **Milestone:** a wide dashed rectangle across the path, labelled "MILESTONE: can build a basic HTTP server".
- **Title** at the top (size 28), a **legend** of the four colours in the top-right corner, and the **sources** in small text at the bottom.

Before saving, check that the file is valid JSON and that every binding is declared on both sides, as the schema reference describes.

## 5. Write the text version

The same roadmap as `docs/roadmap-<slug>.md`, for reading without the diagram:

```markdown
# Roadmap: Backend development

> Made: 2026-03-09 · 14 topics: 3 solid, 2 learned, 1 weak, 8 new

## Phase 1: Foundations

- [x] **HTTP basics** (solid) — requests, responses, status codes
- [ ] **Routing** (new) — needs: HTTP basics  ← YOU ARE HERE

> MILESTONE: can serve a page from your own server

## Order

1. HTTP basics, then routing
2. Databases and authentication (in either order)

## Sources

- [Source](https://example.org) — used for the topic order
```

`[x]` only for `solid` topics.

## 6. Save and record

Save `docs/roadmap-<slug>.excalidraw` and `docs/roadmap-<slug>.md`. If they exist, read them first and keep the student's edits where you can.

Call `plan-topics` with the course and the topics the student has no record for, with their `prerequisites`. Then call `seen` with `"activity": "roadmap"` and the diagram file.

## 7. Report back

Return a short summary for the tutor to pass on: both file paths, how to open the diagram (at excalidraw.com choose the menu, "Open", then the file; or the Excalidraw extension in VS Code), the count of topics by status, where "you are here" points, and the next milestone.
