# Changelog

## 2.0.0

The plugin is now called `teacher`, students no longer type commands, and saving progress is done by code instead of by instruction. See "Updating from 1.x" in the README; saved progress and existing learning folders carry over.

### Breaking

- Renamed the plugin from `claude-teacher` to `teacher`. Claude Code reserves names beginning with `claude-`, and the old name fails `claude plugin validate`. The marketplace lists the rename, so an existing install is carried over; it needs `/plugin install teacher@claude-teacher-marketplace` once to fetch the new files.
- Skills are no longer slash commands. Every skill is chosen by Claude from what the student says (`user-invocable: false`). `init-edu` became `start-learning`, `reset-edu` became `reset-progress`, and `motivate` was folded into the tutor style.
- Four of the five hooks were removed: the per-message reminder, the end-of-response save request, and the two tool hooks. Only the read-only session-start summary remains.

### Added

- **Tutor output style** (`teacher:Tutor`), selected per learning folder. It carries the teaching rules, so they update with the plugin instead of being copied into each project's `CLAUDE.md`.
- **Explanations in levels** (`explain`): one breath, everyday picture, real example, how it works, precise version. "Simpler" and "deeper" move along the ladder, and the level that worked is remembered per topic. Age is no longer asked, stored or used.
- **Save helper** (`scripts/progress.py`): one plain Python file that performs every read and write of student progress. It backs up a file before changing it, writes nothing until a whole operation has succeeded, refuses to overwrite a file it cannot read, never follows a link out of the progress folder, applies each assessment exactly once, lets one session write at a time, never deletes records, and has a `--dry-run` mode. It reads every record shape that 1.x wrote.
- **Courses:** each learning folder is a course with its own review list. Topics saved before 2.0 belong to every course.
- **Review sessions** (`review`) with cards spaced by the student's own grade, and **teach-back** (`teach-back`), where the student explains a topic and the tutor finds the gaps.
- **Setup by conversation:** saying what you want to learn sets the folder up. It writes the marker and one settings line, and nothing else.
- **Quiet, narrow permissions:** the `save-progress` skill is the only part that asks for a permission, and it covers exactly the save command and reading the plugin's own files. A student approves it once per folder; in a tested interactive lesson, setup asked three times and later messages not at all. The request travels as one quoted argument, because a request on standard input does not match the rule and made Claude Code offer "don't ask again for: python3 *".
- **Repository rules as tests:** plain text only, no `bin/` folder, no minified code, no networking or process-launching in shipped code, no slash commands in instructions.
- **Behaviour evals** in `evals/` and an icon.

### Changed

- Reset archives the progress folder under a dated name instead of deleting it.
- Animated demos are one self-contained file in plain JavaScript and CSS: no CDN, no libraries, works offline. Lesson text is inserted as text, and the template takes its title from one place.
- `research` and `roadmap` run in a separate subagent so a long search does not fill the lesson's context.
- Notes, diagrams and plans are saved once, in the folder's `docs/`, instead of twice.
- Quizzes check their facts before the first question instead of searching after every answer.
- The session-start summary finds the learning folder from a subfolder, greets only on a fresh start, and no longer mentions commands.
- CI also runs the validator, shellcheck and a macOS job.

### Fixed

- Replies no longer end with a line saying there was nothing to save.
- In demos, arrow keys, R and F stopped working after any button was clicked.
- A first explanation could go unrecorded because it was treated as passive reading.
- Session-log examples lacked the event id the data rules required, and challenges had no id at all, so a repeated save could count them twice.
- The README described an age-based tone table that no skill implemented.

### Removed

- The encouragement quote fetched from an online API.
- Duplicate copies of saved documents in the progress folder's `docs/` (existing ones are left in place).

### Limits

- Tutoring quality still depends on Claude following the style and skills; the evals sample that behaviour, they do not prove it.
- Saves take turns through a lock file. A session whose save is refused because another is writing retries once; it does not queue.
- Without Python 3.8+, saving falls back to written instructions (`references/manual-saving.md`).

## 1.10.0

- Start lessons after a topic and starting-level question; skip answers already supplied and leave personal preferences optional for later.
- Remove the required runtime check and manual-mode handoff from onboarding. Keep the runtime script as an optional diagnostic and do not ask learners to install helper tools.
- Include loading progress, saving new learning, and ending lessons in the managed project instructions, whether or not hook reminders run. Recognize ordinary requests such as “save this” and “I'm done for today.”
- Keep validation, permission handling, and truthful save reporting in the shared data contract. These routines depend on Claude following the instructions and completing its file operations; hook tests do not establish end-to-end teaching reliability.
- Update the README with installation inside Claude Code, the shorter onboarding flow, and the remaining platform limits of the optional Bash hooks. Existing users can rerun init-edu to refresh their managed teaching block without resetting history.

## 1.9.4

- Sync the README with runtime fallback, manual saving, explicit hook checks, and the hook review guide. Clarify checkpoint requests, review summaries, repeat setup, and development dependencies.

## 1.9.3

- Make runtime checks explicit in each event script; loading helpers no longer runs checks or exits the hook.
- Expand JSON operations, review formatting, and teaching instructions for manual review. Use descriptive names and limit Python exception handling to expected input and file errors.
- Add a hook code guide covering entry points, data access, output, and failure handling, plus readability rules for future changes.

## 1.9.2

- Make jq optional when Python 3.8+ is already installed. Probe JSON capabilities and use the Python standard library when jq is missing or broken; no packages are downloaded or installed.
- Check automatic-feature support during onboarding and repeat setup. Explain manual saving when support is unavailable and preserve that limitation in the project's teaching instructions.
- Keep project opt-in, malformed-input handling, review limits, and checkpoint loop protection on both JSON backends. Run Python in isolated mode without writing cache files, and process the topic queue in one Python invocation.
- Add regression coverage for both backends, unavailable/broken tools, escaped labels, Python import isolation, and a 500-topic review queue.

## 1.9.1 — 2026-09-06

### Fixes

- Preserve existing project instructions, output styles, unrelated hook handlers, and student history during setup. Setup and reset are explicit user commands. Keep personal profile data out of shared project instructions by default.
- Resolve the same `CLAUDE_TEACHER_DB` path in every skill and hook; use cache-safe paths for bundled resources and namespaced skill commands.
- Use unique quiz attempt IDs and idempotent merge instructions. Preserve review dates during passive engagement and repeated saves; exclude planned, untaught topics from review queues.
- Validate hook inputs and markers, honor explicit opt-out, skip subagent activity, and handle corrupt DB records without overwriting them.
- Calculate overdue calendar days without DST errors and cap injected review lists. Avoid attributing Claude's tool calls or infrastructure failures to the student.
- Treat Stop as the end of a response, with one guarded checkpoint continuation. Remove unreliable English save-phrase detection and avoid duplicate session-end events.
- Fix demo progress updates, isolated/optional local storage, idle animation work, keyboard handling, fullscreen fallback, canvas pill opacity, narrow-screen header layout, and accessible controls. Show an explanation when CDN libraries fail to load.
- Fix Anki metadata headers so field names are not imported as a card. Remove unsourced “verified” motivational fallbacks and answer-revealing quiz option descriptions.
- Make Excalidraw JSON examples parseable and supply the missing target label. Resolve conflicting roadmap palette/container guidance.

### Maintenance

- Move repository-only developer guidance to `.claude/CLAUDE.md`; use a separate onboarding template and shared education-data reference for runtime instructions.
- Add focused hook and demo regression checks. Validate the plugin manifest and marketplace separately.
- Align integration with the current official [plugins](https://code.claude.com/docs/en/plugins-reference), [hooks](https://code.claude.com/docs/en/hooks), and [skills](https://code.claude.com/docs/en/skills) documentation. Retain documented exec-form `args` and Stop `additionalContext` support.

### Validation and limits

- Both manifests pass Claude Code 2.1.260 strict validation; its component inventory discovers 15 skills and 5 hooks.
- Local hook coverage includes malformed input, project isolation, custom/cache paths containing special characters, DST, review limits, and loop prevention. Demo checks cover storage and drawing behavior.
- A generated five-step demo was checked in the browser for playback/progress, navigation, reset, restored step, light/dark themes, and narrow-screen layout, with no console errors.
- Tutoring, onboarding, and data-merge instructions still depend on Claude following the skills. A full multi-turn student session and simultaneous DB writers are not covered by deterministic tests. Hooks cannot guarantee saving after interruption, permission denial, or an API failure.
