---
name: ascii
description: Draw a quick text diagram directly in the conversation. Use for a simple visual of a sequence, flow, layout, hierarchy or comparison with up to about ten parts. For structures with many parts use excalidraw; for anything that moves or changes step by step use demo.
user-invocable: false
---

# Text diagram

What to draw: $ARGUMENTS

Saving and loading progress: in this turn, before you run the save helper or read any of this plugin's files, load the save-progress skill; it is what allows both. Follow `${CLAUDE_PLUGIN_ROOT}/references/saving-progress.md` (read it once per session). Session id: `${CLAUDE_SESSION_ID}`.

## Pick the form

| The idea is about | Draw |
| --- | --- |
| Messages or steps in order | Sequence diagram |
| Decisions and states | Flowchart |
| Bytes, fields, memory layout | Grid or table |
| Parts and how they connect | Boxes in layers |
| Two things side by side | Two columns |
| Parents and children | Tree |

## Characters

- Standard boxes and lines: `─ │ ┌ ┐ └ ┘ ├ ┤ ┬ ┴ ┼`
- Outer boundaries and emphasis: `═ ║ ╔ ╗ ╚ ╝ ╠ ╣ ╦ ╩ ╬`
- Optional or weak links: `┄ ┆`
- Arrows: `→ ← ↑ ↓ ↔ ▶ ◀ ▲ ▼`
- Shading for bars: `░ ▒ ▓ █`
- Left out: `⋮` and `⋯`

Do not mix plain `+ - |` with box-drawing characters in one diagram. Protocol headers in the RFC style are the exception: draw those entirely in plain `+-+-+`.

## Examples

```text
  Client              Server
    │                    │
    │   SYN (seq=x)      │
    │───────────────────▶│
    │                    │
    │  SYN-ACK (seq=y)   │
    │◀───────────────────│
```

```text
  ┌─────────┐
  │  Start  │
  └────┬────┘
       ▼
  condition? ──no──▶ Action B
       │
      yes
       ▼
  Action A
```

Write a decision as `condition?` with labelled branches; diamond shapes do not survive in text.

## Steps

1. Check the facts the diagram will state, and keep the source link.
2. Draw it in a `text` code block: at most 78 characters wide, padding inside boxes, equal box widths where possible, connectors centred. Misaligned text art is worse than none, so count the columns. More than about 40 lines or 10 parts means two smaller diagrams.
3. Underneath, explain briefly: what it shows, why it works that way, any new term, and what people usually get wrong.
4. If it is worth keeping, save the diagram and explanation to `docs/<concept>.md` and record it with `seen` (`"activity": "diagram"`).
