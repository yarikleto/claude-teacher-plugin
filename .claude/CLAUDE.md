# Teacher plugin — developer guide

This file is repository guidance, not shipped tutoring context. Runtime instructions come from the output style, the skills and the one hook.

## Versioning

Always bump `.claude-plugin/plugin.json` when changing the plugin. Use semver: patch for fixes and wording, minor for new skills or features, major for breaking changes. `plugin.json` is the only version source, and each version needs a `CHANGELOG.md` entry.

## Structure

- `.claude-plugin/plugin.json`: plugin manifest. `.claude-plugin/marketplace.json`: this repository's marketplace, including the `renames` map from `claude-teacher`.
- `output-styles/tutor.md`: the tutor's behaviour and the table that routes situations to skills.
- `skills/`: 17 skills, all chosen by Claude (`user-invocable: false`). Templates and references live beside their skill.
- `references/saving-progress.md`: how skills save and load, and what counts as evidence. `references/manual-saving.md`: the fallback without Python.
- `scripts/progress.py`: the only code that writes student data.
- `hooks/hooks.json`: one SessionStart registration in exec form. `hooks/session-start.sh` and `hooks/lib/`: read-only summary with jq and Python backends.
- `tests/`: hook, helper, demo and repository-rule tests. `evals/`: behaviour checks for `claude plugin eval`.

Keep the skill and hook counts in the README badges and this guide in sync; a test checks them.

## What the owner asked for

1. **No commands.** Students never type a slash command or name a skill. Instructions offer things in plain words and the tutor acts. Do not add features that depend on typed commands.
2. **Explain in levels, never by age.** No questionnaire, no age, no guessing who the student is.
3. **Readable and safe.** Everything shipped is plain text a user or an agent can read: no binaries, no `bin/` folder, no minified or bundled code, no downloads, no network calls from shipped code. When choosing between designs, prefer the one that is safer for the student and less alarming to install.
4. **Backward compatible.** Progress written by any earlier version must keep loading, and folders set up by earlier versions must keep working without re-running setup.

## Invariants

1. The hook calls `teach_is_learning_project` before emitting anything. Respect `enabled: false`, keep the legacy `memory/knowledge_gaps.md` marker, skip subagent activity, and never accept the home folder as a parent learning folder.
2. Hooks only read. They emit structured `hookSpecificOutput` through `teach_emit_context`, name no slash commands, and greet only when `source` is `startup`.
3. Keep exec-form path placeholders in `args`; no shell interpolation or unquoted plugin paths. The plugin must load from cache paths containing spaces and apostrophes.
4. Do not add a Stop hook that continues the conversation, or a per-message reminder. The first made every reply end with a line about saving; the second repeated the same text on every turn. Rules belong in the output style.
5. Only `save-progress` declares `allowed-tools`, and only this pair: the save helper command with its request as one quoted argument, and reading the plugin's own files. A skill's permission lasts one turn, so every turn that saves loads that skill first; the student approves it once per folder. Never send the request on standard input (a heredoc does not match the rule, and Claude Code then offers the student "don't ask again for: python3 *"). A test checks all of this.
6. `scripts/progress.py` is the only writer of student data. It stays one file, standard library only, limited to the modules the repository-rule test allows. It stages every change and writes only after the operation succeeds, holds a lock while writing, writes only inside the progress folder without following links out of it, backs up before changing a file, refuses to overwrite a file it cannot parse, never deletes a record, and applies each assessment once. Reset is a rename to a dated archive. Paths come from validated file names, never from fields inside records.
7. New fields in student records are optional and old fields are never removed or renamed. Records saved by any earlier version must keep loading, including odd shapes (single values where lists are expected, capitalised statuses, numeric strings, file names with dots or spaces). Add an upgrade test for any change to stored data.
8. Setup writes two project files: `.claude/claude-teacher.json` and the `outputStyle` line in `.claude/settings.local.json`. It never edits `CLAUDE.md` or `.claude/settings.json` except to remove what an earlier version of this plugin wrote, with the student's consent, and it never writes permission rules.
9. All skills honor `CLAUDE_TEACHER_DB` through the helper. Reference bundled files with `${CLAUDE_PLUGIN_ROOT}` or `${CLAUDE_SKILL_DIR}`.
10. Exercise the hook with each JSON backend in isolation. When neither is available it stays quiet. Run Python in isolated mode (`-I -B`).
11. Keep setup accessible to beginners: ask only for a missing topic and starting point, never require installing a tool, explain real failures plainly, and never claim an unverified save.
12. Passive engagement (reading, diagrams, demos, repeated saves) never moves a review date. Only a finished assessment does.

## Hook and helper readability

- Keep the flow explicit: runtime check, project guard, read, output.
- Loading a helper must not run checks or exit the caller.
- Use descriptive names and small functions; say in a comment why a rule exists.
- Parse input as data. No eval, encoded code, dynamic code generation or downloads.
- Explain expected silent failures; do not hide programming errors behind broad exception handlers.
- Keep `hooks/README.md` and the README's "Is it safe?" table accurate about file access, commands and effects.

## Validation

Run from the repository root:

```bash
python3 -m unittest discover -s tests -v
node --test tests/demo.test.cjs
claude plugin validate .claude-plugin/plugin.json --strict
claude plugin validate . --strict
```

Behaviour checks cost tokens and run on your own account:

```bash
claude plugin eval . --trust-plugin --runs 1
```

For interactive smoke testing, use `claude --permission-mode default --plugin-dir /absolute/path/to/this/repo` from a disposable folder with `CLAUDE_TEACHER_DB` pointing at a scratch directory. Use the default permission mode: an "auto" or allow-listed setup hides the prompts a new student sees. A first lesson should ask three times (the save tool, the marker file, the settings line) and later messages not at all. Say you want to learn something, ask for an explanation, a quiz and your progress, then end the lesson. Keep real student data out of tests.

## Documentation references

Check current official docs when changing integration behaviour:

- https://code.claude.com/docs/en/plugins-reference
- https://code.claude.com/docs/en/hooks
- https://code.claude.com/docs/en/skills
- https://code.claude.com/docs/en/output-styles
- https://code.claude.com/docs/en/plugin-marketplaces
- https://code.claude.com/docs/en/plugin-evals
