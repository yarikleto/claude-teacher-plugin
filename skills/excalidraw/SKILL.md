---
name: excalidraw
description: Build an editable diagram file for a structure with many parts, such as a system architecture, a layered design, a data structure or a detailed flow. Use when a picture needs five or more connected parts or the student wants to rearrange and annotate it. For a quick sketch in the conversation use ascii; for anything that moves use demo.
user-invocable: false
---

# Editable diagram

What to draw: $ARGUMENTS

Saving and loading progress: in this turn, before you run the save helper or read any of this plugin's files, load the save-progress skill; it is what allows both. Follow `${CLAUDE_PLUGIN_ROOT}/references/saving-progress.md` (read it once per session). Session id: `${CLAUDE_SESSION_ID}`.

Generate an `.excalidraw` file with an explanation. The student can open it at [excalidraw.com](https://excalidraw.com) or with the Excalidraw extension for VS Code, then move, edit and annotate it.

---

## Philosophy

### Diagrams Should ARGUE, Not DISPLAY

A diagram is not a picture — it is a visual argument. Every shape, arrow, and color must advance the student's understanding. If an element does not teach something, remove it.

### Isomorphism Test

If you removed ALL text from the diagram, would the spatial structure alone communicate the concept? The layout, grouping, arrow directions, and color coding should carry meaning independently of labels.

### Education Test

Could someone who knows nothing about this topic learn something concrete from this diagram? Not just "see a pretty picture" but actually understand a relationship, flow, or structure they did not understand before.

---

## Reference files

Read these three files before writing any diagram; they hold the exact colours, element templates and binding rules, and memory is not a substitute:

1. `${CLAUDE_SKILL_DIR}/references/color-palette.md`
2. `${CLAUDE_SKILL_DIR}/references/element-templates.md`
3. `${CLAUDE_SKILL_DIR}/references/json-schema.md`

---

## Depth Assessment

Before building, assess the complexity the student needs:

### Simple / Conceptual

- Abstract shapes, overview flows, high-level architecture
- 5-15 elements total
- No evidence artifacts needed
- One zoom level

### Comprehensive / Technical

- MUST include evidence artifacts (real code, real JSON, real event names, real packet contents)
- 15-50+ elements
- Multiple zoom levels
- Shows what actually happens, not just the abstract idea

Choose depth based on the student's level and the concept's complexity. When in doubt, go comprehensive — concrete evidence teaches better than abstract boxes.

---

## Multi-Zoom Architecture

Large diagrams should work at three levels of detail:

### Level 1 — Summary Flow

The bird's-eye view. 5-8 major shapes connected by arrows. A student glancing at this level gets the overall flow or structure. Use large labels (fontSize 24-28) and primary colors.

### Level 2 — Section Boundaries

Logical grouping within the flow. Dashed boundary rectangles or spatial clustering. Section headers (fontSize 20-24) label each group. This is where the diagram's "chapters" become visible.

### Level 3 — Evidence Artifacts

The concrete details. Real code, JSON payloads, event names, packet contents inside dark evidence artifact boxes. fontSize 14-16. This level answers "but what does it actually look like?"

---

## Container Discipline

Boxes around text are expensive — they add visual noise and make diagrams feel like PowerPoint slides.

### Rules

1. **Default to free-floating text.** Most labels, annotations, and descriptions should be plain text positioned near the relevant element.
2. **Add containers only when they serve a purpose:**
   - The shape IS the concept (a server, a database, a component)
   - The shape needs arrows connecting to/from it
   - The shape represents a boundary or grouping
3. **Prefer free-floating annotations; use bound labels where nodes need them.** Node-heavy roadmaps can legitimately have more bound labels; prioritize legibility and correct bindings.
4. **Use font size, weight, and color for hierarchy** instead of wrapping everything in rectangles. A 28px dark title vs a 14px gray annotation needs no box to show importance.

---

## Visual Pattern Library

Choose the pattern that best matches the concept's structure. Combine patterns for complex diagrams.

### Fan-Out (one source, many outputs)

```
         +--> B
    A ---+--> C
         +--> D
```

Use for: event emission, broadcast, one-to-many relationships, API responses consumed by multiple services.

### Convergence (many inputs, one result)

```
    A --+
    B --+--> D
    C --+
```

Use for: aggregation, reduce operations, load balancers, merging streams.

### Tree (hierarchical parent-child)

```
         A
        / \
       B   C
      / \
     D   E
```

Use for: DOM trees, file systems, inheritance, organizational charts, ASTs.

### Timeline / Sequence (ordered flow)

```
    A --> B --> C --> D
```

Use for: request lifecycle, protocol handshakes, pipeline stages, state machines. Can be horizontal (left-to-right) or vertical (top-to-bottom).

### Spiral / Cycle (recurring process)

```
    A --> B
    ^     |
    |     v
    D <-- C
```

Use for: event loops, retry logic, feedback systems, iterative processes.

### Assembly Line (pipeline with transformations)

```
    [raw] --> |Stage 1| --> |Stage 2| --> |Stage 3| --> [done]
```

Use for: compilation pipeline, CI/CD, data processing, middleware chains. Show what transforms at each stage.

### Side-by-Side (comparison)

```
    | Concept A  |  | Concept B  |
    |  - point   |  |  - point   |
    |  - point   |  |  - point   |
```

Use for: TCP vs UDP, SQL vs NoSQL, sync vs async, before/after.

### Gap / Break (problem to solution)

```
    [Problem state]  ~~gap~~  [Solution state]
```

Use for: debugging visualization, refactoring before/after, migration steps.

---

## Section-by-Section Build Strategy

Large diagrams must be built incrementally, not all at once.

### 1. Plan Sections

Divide the diagram into 2-5 logical sections. Each section is a coherent visual unit.

### 2. Namespace IDs and Seeds

Use descriptive string IDs and namespace seeds by section:

- Section 1 elements: seeds `100xxx` (e.g., `100001`, `100010`, `100020`)
- Section 2 elements: seeds `200xxx`
- Section 3 elements: seeds `300xxx`
- Cross-section arrows: seeds `900xxx`

ID examples: `"client_rect"`, `"server_rect"`, `"arrow_syn"`, `"evidence_packet"`, `"title_text"`

### 3. Build One Section at a Time

Generate the JSON for section 1 completely, then section 2, etc. This avoids mistakes from trying to hold 50+ elements in working memory at once.

### 4. Connect Sections Last

Cross-section arrows and references come after all sections are built. Update `boundElements` arrays on previously defined shapes when adding arrows to them.

### 5. Final Assembly

Combine all sections into a single `elements` array. Verify all cross-references are consistent.

---

## Process

1. **Check the facts** against official documentation or standards, and keep the source link. Do not draw something you have not checked.

2. **Assess depth** — simple/conceptual or comprehensive/technical? Based on student level and concept complexity.

3. **Map concepts to visual patterns** — which pattern(s) from the library match this concept's structure? Sketch the layout mentally.

4. **Plan layout with multi-zoom levels** — where does the Level 1 summary flow go? Where do Level 3 evidence artifacts attach? Plan spatial regions.

5. **Read the three reference files** listed above.

6. **Build JSON section-by-section** — follow the section-by-section strategy above. Use templates from element-templates.md as starting points.

7. **Save the file** to `docs/<concept-name>.excalidraw`

8. **Write educational explanation** alongside the diagram:
   - **What the diagram shows** — walk through each section
   - **Why it works this way** — reasoning behind the design
   - **Key concepts** — define terms that might be new
   - **Evidence highlights** — point out what the evidence artifacts reveal
   - **Common pitfalls** — what people often misunderstand
   - **Sources** — links to official docs, RFCs, or standards

9. **Save the explanation** to `docs/<concept-name>.md` (or append if it already exists) — note that an Excalidraw diagram is available.

---

## Layout Rules

- **Grid alignment:** Use coordinates that are multiples of 20
- **Minimum spacing:** 40px between unrelated elements, 20px padding inside containers
- **Text sizing:** Title 28px, section headers 24px, labels 20px, annotations 16px, evidence 14px
- **Max diagram size:** ~1400px wide, ~1000px tall. If larger, split into multiple diagrams
- **Arrow routing:** Prefer straight horizontal/vertical arrows. Use waypoints (multiple points) for complex routing
- **Grouping:** Use `groupIds` to group related elements so they move together
- **Evidence placement:** Evidence artifacts sit near the element they describe, slightly offset and smaller

---

## Quality Checklist

Before saving any diagram, verify:

- [ ] **Isomorphism Test** — structure communicates without text
- [ ] **Education Test** — someone can learn something concrete from this
- [ ] **Containers** — each container communicates a node or grouping; bound node labels remain editable
- [ ] **Binding consistency** — every `boundElements` entry has a matching `containerId` or `startBinding`/`endBinding`; every `containerId` has a matching `boundElements` entry; every arrow binding has matching `boundElements` on both connected shapes
- [ ] **Descriptive string IDs** — no generic `"id1"`, `"id2"`. Use `"server_rect"`, `"arrow_request"`, `"evidence_payload"`
- [ ] **Colors from palette** — all colors come from `${CLAUDE_SKILL_DIR}/references/color-palette.md`
- [ ] **fontFamily: 3** — monospace for all text elements
- [ ] **roughness: 0** — clean lines for all elements
- [ ] **fillStyle: "solid"** — unless there is a specific reason for hatching
- [ ] **Valid JSON** — parseable, no trailing commas, no comments in output
- [ ] **Title present** — every diagram has a title text element
- [ ] **Source attribution** — small text at bottom with reference link

---

## After saving

1. Save the diagram as `docs/<concept>.excalidraw` and the explanation as `docs/<concept>.md`. Read an existing file first and keep the student's edits.
2. Record it with `seen` (`"activity": "diagram"`, the file, and the topic's slug if it is a saved one).
3. Tell the student how to open it: at [excalidraw.com](https://excalidraw.com) choose the menu, then "Open", then the file; or install the Excalidraw extension in VS Code and open the file there. Everything in it can be moved and edited.
