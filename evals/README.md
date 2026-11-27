# Behaviour checks

These cases sample how the tutor behaves; the unit tests in `tests/` cover the code. Each case is a prompt plus graders. They run real Claude sessions on your own account, so they cost tokens (a full run with one attempt per case cost a few cents on a small model).

```bash
# From the repository root.
claude plugin eval . --trust-plugin --scaffold --runs 1 --no-publish
```

- The eval runner gives every case a throwaway home folder and isolated settings, so a run cannot see or change real progress.
- Cases tagged `needs-scaffold` test the tutor inside a learning folder. `--scaffold` lets each one run its `learning-folder.sh`, which writes a folder marker and a small sample of progress into the throwaway home. The script stops if the home folder is not a temporary one.
- In these runs the tutor style is not selected through settings (the runner ignores project settings); the session-start hook points Claude at the tutor rules instead, which is the same path a real folder uses when the style is not active.
- Cases get read-only tools and the Skill tool. One case also asks for Bash so the tutor can attempt to record a topic; the runner denies the command unless you add `--allow-tools "Bash(python3:*)"`, and the grader only checks that the save was attempted.
- The other cases run in a folder that is not set up, the way a new student first meets the plugin.
- A grader named `skill-fired` checks that Claude chose the expected skill from plain words. `no-commands` fails if a reply sends the student to a slash command.
- Results are written to `evals/results/`, which git ignores.

A passing run is a sample, not a proof: model behaviour varies between runs, and so do the graders that use a model as judge. While this suite was written, `explain-like-i-am-five` rejected roughly one good answer in four. Use `--runs 3` or more before drawing conclusions from a failure.
