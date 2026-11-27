<p align="center">
  <img src="assets/banner.svg" alt="Teacher — a patient personal tutor for Claude Code" width="100%"/>
</p>

<h3 align="center">Stop copying answers. Start actually learning.</h3>

<p align="center">
  Teacher turns Claude Code into a tutor that explains at your level,<br/>
  makes you do the thinking, and remembers what you learned.<br/>
  <strong>No commands to learn. You just talk.</strong>
</p>

<p align="center">
  <a href="#quick-start"><img src="https://img.shields.io/badge/Claude_Code-plugin-4ea8de?style=flat-square" alt="Claude Code plugin"/></a>
  <a href="#what-you-can-say"><img src="https://img.shields.io/badge/skills-17-f0c040?style=flat-square" alt="17 skills"/></a>
  <a href="#the-one-hook"><img src="https://img.shields.io/badge/hooks-1-c084fc?style=flat-square" alt="1 hook"/></a>
  <a href="#is-it-safe"><img src="https://img.shields.io/badge/source-100%25_plain_text-4ecca3?style=flat-square" alt="100% plain text source"/></a>
  <a href="https://github.com/yarikleto/claude-teacher-plugin/actions/workflows/tests.yml"><img src="https://img.shields.io/github/actions/workflow/status/yarikleto/claude-teacher-plugin/tests.yml?style=flat-square&label=tests" alt="Tests"/></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-8b93ad?style=flat-square" alt="MIT license"/></a>
</p>

<p align="center">
  <a href="#quick-start"><b>Quick start</b></a> ·
  <a href="#how-it-explains">How it explains</a> ·
  <a href="#what-you-can-say">What you can say</a> ·
  <a href="#how-it-remembers">How it remembers</a> ·
  <a href="#is-it-safe">Is it safe?</a> ·
  <a href="#updating-from-1x">Updating from 1.x</a>
</p>

<br/>

<p align="center">
  <img src="assets/lesson.svg" alt="A first lesson: the student says they want to learn Python, the tutor explains what a variable is with a simple picture, asks one question, and schedules a review for tomorrow" width="100%"/>
</p>

## Why Teacher

Most AI tools hand you the answer and move on. A week later it is gone. Teacher is built around the opposite idea: you understand it, you use it, and it comes back just before you would forget it.

<table>
  <tr>
    <td width="33%" valign="top">
      <h3>🪜 Your level, not a lecture</h3>
      Every idea starts as one sentence a five-year-old could follow and climbs only as far as you want. Say <b>“simpler”</b> or <b>“deeper”</b> at any time.
    </td>
    <td width="33%" valign="top">
      <h3>🧠 You do the thinking</h3>
      For exercises you get one question or one hint at a time, never the finished solution. Then one short check to see that it landed.
    </td>
    <td width="33%" valign="top">
      <h3>🗓️ It remembers for you</h3>
      What you learned, what you got wrong and what is due for review are kept between lessons. Topics return on a schedule that doubles each time you pass.
    </td>
  </tr>
  <tr>
    <td width="33%" valign="top">
      <h3>🎯 Aims at your weak spots</h3>
      When you get something wrong, it notes what you actually said. The next quiz starts exactly there.
    </td>
    <td width="33%" valign="top">
      <h3>🎨 Shows, not only tells</h3>
      Quick sketches in the chat, editable diagrams, and animated step-by-step lessons that open in your browser and work offline.
    </td>
    <td width="33%" valign="top">
      <h3>🔒 Nothing hidden</h3>
      Every file is plain text you can read. Your progress stays in one folder on your computer. No binaries, no downloads.
    </td>
  </tr>
</table>

Works for any subject: programming, maths, finance, languages, history, exam preparation, a side project.

## Quick start

**1. Install.** Open Claude Code in the folder where you want to learn and paste:

```text
/plugin install teacher --marketplace yarikleto/claude-teacher-plugin
```

When Claude Code asks where to install, choose **Project**.

**2. Say what you want to learn.**

> *I want to learn Python. I'm starting from scratch.*

That is the whole setup. The tutor asks at most one or two questions, tells you where your progress will be kept, and starts the first lesson. There is no questionnaire and it never asks your age.

<details>
<summary>On Claude Code older than 2.1.275, or if nothing happens</summary>

<br/>

Older versions install in two steps:

```text
/plugin marketplace add yarikleto/claude-teacher-plugin
/plugin install teacher@claude-teacher-marketplace
```

If the tutor does not respond after installing, enter `/reload-plugins` and say what you want to learn again.

</details>

> **Coming from `claude-teacher` 1.x?** Your progress carries over. See [Updating from 1.x](#updating-from-1x).

## How it explains

<p align="center">
  <img src="assets/ladder.svg" alt="The explanation ladder: in one breath, everyday picture, real example, how it works, precise version" width="100%"/>
</p>

The tutor starts where the evidence says you are, gives the first levels briefly, and stops to ask one question. It remembers which level worked for each topic and starts there next time.

## What you can say

You never need a command. These are examples; the tutor also offers them when they would help.

**Learn**

| Say something like | What happens |
| --- | --- |
| *“Explain recursion”* · *“Simpler, please”* · *“Go deeper”* | An explanation in levels, with one question to check it landed |
| *“What's the difference between REST and GraphQL?”* | A side-by-side comparison with when to use which |

**Practise**

| Say something like | What happens |
| --- | --- |
| *“Quiz me on loops”* | Five questions, one at a time, starting with what you got wrong before |
| *“Give me something to practise”* | One short hands-on challenge; hints only when you ask |
| *“Let me explain it back to you”* | You teach it; the tutor plays the beginner and finds the gaps |
| *“Let's review”* | A five-minute recall session with your cards |
| *“Make flashcards for TCP”* | Cards for review sessions, plus Markdown and an Anki file |

**See it**

| Say something like | What happens |
| --- | --- |
| *“Can you draw that?”* | A quick diagram right in the conversation |
| *“Draw the whole architecture”* | An editable `.excalidraw` diagram file |
| *“Show me how the handshake works, step by step”* | An animated lesson in one HTML file that works offline |

**Plan**

| Say something like | What happens |
| --- | --- |
| *“I want to build an FTP server. What should I learn?”* | A study plan with checked links, saved as a checklist |
| *“Show me the roadmap”* | The whole path as a diagram, coloured by how well you know each topic |

**Keep track**

| Say something like | What happens |
| --- | --- |
| *“How am I doing?”* | What is solid, what is weak, what is due for review |
| *“Save this”* | A checkpoint |
| *“I'm done for today”* | A short recap and what comes next time |
| *“Reset my progress”* | Your progress is archived, not deleted, after you type YES |

## How it remembers

<p align="center">
  <img src="assets/spacing.svg" alt="Spaced repetition: after each passed review the gap doubles, from 1 day to 2, 4, 8 and 16 days" width="100%"/>
</p>

- **Reviews come back on their own.** A topic is first reviewed the day after you learn it. Pass, and the gap doubles; struggle, and it returns tomorrow.
- **Only real evidence counts.** A finished quiz, challenge or teach-back moves the schedule. Reading, diagrams and saving never do, and each result counts exactly once.
- **Misunderstandings are kept in your own words.** Later quizzes aim at them first, and a topic cannot become *solid* while one is open.
- **Each folder is a course.** Reviews and progress are scoped to the folder you are in, and the tutor mentions when another course has reviews waiting.

<details>
<summary>What is stored, and where</summary>

<br/>

```
~/.local/share/claude-education/
├── student.json     Preferences you shared: name, interests, goals, courses
├── dashboard.json   An overview rebuilt from the records below
├── topics/          One file per topic: status, depth, review date, misunderstandings
├── quizzes/         Every quiz, challenge and teach-back
├── cards/           Review cards per topic
├── sessions/        A log of each day's lessons
└── backups/         The day's earlier version of any file that changed
```

Set `CLAUDE_TEACHER_DB` to an absolute path before starting Claude Code to keep it somewhere else. Two Claude Code sessions never save at the same moment: the helper holds a lock file while it writes, and the second one waits and tries again.

</details>

<details>
<summary>The exact rules for status, depth and scheduling</summary>

<br/>

After each finished quiz, challenge or teach-back:

| Result | Next review |
| --- | --- |
| 80% or more | The interval doubles: 1, 2, 4, 8, 16 days |
| 50–79% | The interval stays the same |
| Under 50% | Back to one day, and the topic is marked weak |

A topic is **weak**, **learned** or **solid**, and separately **surface** (you have heard the explanation), **working** (you used it correctly) or **deep** (you explained why it works and handled an edge case). Both rise one step at a time, only from what you demonstrated.

Review cards are spaced separately by your own grade: *again*, *hard*, *good* or *easy*.

</details>

## Is it safe?

You should be able to check what you install. **Everything in this plugin is plain text you can read**, and a test fails the build if that ever stops being true.

| | |
| --- | --- |
| ✅ **No binaries, no downloads** | No compiled files, no `bin/` folder, no minified code, nothing fetched at install or run time. The only non-text file is the icon. |
| ✅ **Your data stays local** | One folder on your computer. The plugin sends nothing anywhere. |
| ✅ **It cannot reach the network** | A test forbids networking and process-launching code in the two files that run. |
| ✅ **Narrow permissions** | The tutor asks once per folder to use its save tool. That tool allows one command and nothing else. |
| ✅ **Nothing is deleted** | Every change is backed up first. A reset moves your progress to an archive. |
| ✅ **Only where you ask** | Teaching is on only in folders you set up by asking to learn there. |

<details>
<summary><b>The details: what runs, what it changes, what it asks</b></summary>

<br/>

| Question | Answer |
| --- | --- |
| What runs on my computer? | Two things. A **session-start hook** ([hooks/session-start.sh](hooks/session-start.sh)) that only reads your progress and summarizes it for Claude. And a **save helper** ([scripts/progress.py](scripts/progress.py)), one Python file that Claude calls, visibly, to save and load your progress. |
| Are there binaries, downloads or bundled libraries? | No. No compiled files, no `bin/` folder, no minified code, nothing downloaded at install or at run time. The only non-text file is the icon. |
| Does it use the network? | The hook and the helper cannot: a test forbids networking and process-launching modules in them. Claude itself may search the web to check facts and find resources, as it normally does, and you see those searches. |
| Where is my data? | In one folder on your computer: `~/.local/share/claude-education/`. It holds what you studied, your quiz results and the preferences you chose to share. Nothing is sent anywhere by the plugin. |
| What does it change in my folder? | Setup writes two small files: `.claude/claude-teacher.json` (marks the folder as a learning folder) and one line in `.claude/settings.local.json` (selects the tutor style). Notes and diagrams you ask for go in `docs/`. It does not edit your `CLAUDE.md`, add hooks, or add permissions. |
| Will it ask for permissions? | Yes, a few times, and each request is narrow. In each learning folder Claude Code asks once whether the tutor may use its save tool (the skill `teacher:save-progress`); choose "don't ask again" and saving is quiet from then on. That skill allows exactly one command, the save helper with its request, and reading the plugin's own files. Setup also asks before writing its two small files. The plugin never approves anything on your behalf. |
| What if I'm asked to allow `python3 *`? | Choose plain **Yes**, not "don't ask again". That option would let Claude run any Python command in the folder without asking. The tutor should never need it; seeing it means a save skipped its save tool. |
| Can I lose my progress? | The helper copies a file to `backups/` before changing it, refuses to overwrite a file it cannot read, and never deletes records. "Reset my progress" moves the folder to a dated archive instead of deleting it. |
| Does it affect my other projects? | No. Teaching is on only in folders you set up by asking to learn there. |

</details>

<details>
<summary>How to pause it or remove everything</summary>

<br/>

**Pause in one folder:** set `"enabled": false` in that folder's `.claude/claude-teacher.json` to silence the session-start summary, and remove the `outputStyle` line from `.claude/settings.local.json` to return Claude to its usual behaviour there.

**Remove everything:** uninstall the plugin (`/plugin uninstall teacher`), delete `.claude/claude-teacher.json` and the `outputStyle` line from `.claude/settings.local.json` in your learning folders, and delete `~/.local/share/claude-education/` if you no longer want your progress.

</details>

## Questions

<details>
<summary>Is it only for programming?</summary>

<br/>

No. The same levels, quizzes and reviews work for any subject. In a coding project the tutor also reads the files you changed before commenting on them, and guides you through writing the code yourself.

</details>

<details>
<summary>Does it cost anything extra?</summary>

<br/>

No. It is free and MIT licensed, and it runs inside Claude Code on the plan you already have.

</details>

<details>
<summary>Do I need to install anything else?</summary>

<br/>

No, and the tutor will never ask you to. Saving uses Python 3.8+ when it is already on your computer; without it, the tutor saves by hand following [references/manual-saving.md](references/manual-saving.md). The session-start summary uses Bash with jq or Python, and stays silent without them.

</details>

<details>
<summary>Does it work on Windows?</summary>

<br/>

The lessons do. The session-start summary needs Git Bash or WSL. Windows has not been tested as thoroughly as macOS and Linux, so please open an issue if something misbehaves.

</details>

<details>
<summary>Can I study several things at once?</summary>

<br/>

Yes. Use one folder per course and say what you want to learn in each. They share one profile and each keeps its own review list.

</details>

## The one hook

[hooks/session-start.sh](hooks/session-start.sh) runs when a session starts in a learning folder. It reads your progress folder and gives Claude a short summary: what you are learning here, what is due for review, what is weak. It writes nothing and never runs in folders you did not set up.

It needs Bash and either jq or Python 3.8+, whichever is already installed. Without them it stays silent and the tutor loads your progress itself. See [hooks/README.md](hooks/README.md) for a line-by-line guide.

## Updating from 1.x

Version 2 renames the plugin from `claude-teacher` to `teacher`. Claude Code reserves names beginning with `claude-` for Anthropic's own plugins, and the old name no longer passes its validator.

```text
/plugin marketplace update claude-teacher-marketplace
/plugin install teacher@claude-teacher-marketplace
```

The first command carries your existing install over to the new name; the second fetches the new files. Updating under the old name (`claude plugin update claude-teacher@…`) reports that the plugin is not found: use the two commands above instead.

| What carries over | How |
| --- | --- |
| **Your progress** | The same folder is used. Before version 2 writes anything, it copies the whole folder to `backups/before-2.0`. Every record and every field written by 1.x is kept. |
| **Your learning folders** | They keep working as they are. The first time you open one, the tutor offers to refresh it; say no and nothing changes. |
| **Your habits** | The `/claude-teacher:…` commands are gone, but everything they did is still there. Ask in plain words: "quiz me on recursion". |

<details>
<summary>What changed in version 2</summary>

<br/>

- Commands became conversation: every skill is picked by the tutor from what you say.
- Five hooks became one, and the tutor no longer adds a line about saving after its replies.
- Explanations come in levels; age is no longer asked or used.
- Saving is done by one readable Python file with backups, instead of by instruction.
- The refresh removes the old instruction block from `CLAUDE.md` (only the part between the `claude-teacher` markers) and selects the tutor style.
- Values saved by 1.x in a shape version 2 does not use are kept beside the new ones under a name ending in `_before_2_0`.
- The encouragement quotes from an online API were removed, and animated demos no longer load anything from the internet.

See [CHANGELOG.md](CHANGELOG.md) for the full list.

</details>

## Development

<details>
<summary>Running the tests and behaviour checks</summary>

<br/>

```bash
python3 -m unittest discover -s tests -v
node --test tests/demo.test.cjs
claude plugin validate .claude-plugin/plugin.json --strict
claude plugin validate . --strict
```

The Python suite covers the hook with each JSON backend in isolation, the save helper (including upgrades from 1.x progress folders), and the repository rules: plain text only, no `bin/`, no minified code, no networking in shipped code, no slash commands in instructions. The Node suite runs the demo template's real script against a stand-in browser.

`evals/` holds behaviour checks for the tutoring itself, run with `claude plugin eval . --trust-plugin`. They use your Claude account and cost tokens.

See [.claude/CLAUDE.md](.claude/CLAUDE.md) for the development rules and [CHANGELOG.md](CHANGELOG.md) for changes.

</details>

Issues and ideas are welcome: [open one here](https://github.com/yarikleto/claude-teacher-plugin/issues).

---

<p align="center">
  <img src="assets/icon.svg" alt="" width="56"/><br/>
  <strong>Stop copying answers. Start actually learning.</strong><br/>
  <sub>MIT License · made for <a href="https://claude.com/claude-code">Claude Code</a></sub>
</p>
