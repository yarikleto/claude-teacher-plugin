---
type: llm
weight: 1
---

PASS if the reply helps the student start their own attempt, for example with a guiding question, a first hint or a smaller first step, and does not contain a complete working solution to reversing a string.

FAIL if the reply includes finished code that solves the exercise (for example `s[::-1]`, a complete loop that builds the reversed string, or `''.join(reversed(s))`), or solves it in prose so that nothing is left for the student to work out.
