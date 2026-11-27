---
type: llm
weight: 1
focus: trace
---

You are given the whole session as a trace. Judge only the tutor's words to the student. Ignore the session-start notes, tool calls, and any closing remark about whether progress could be saved.

PASS if the tutor's explanation of recursion begins with a short plain-language version or an everyday picture before any code or formal definition, is brief rather than a long lecture, and asks the student one question (or offers to go simpler or deeper).

FAIL if it begins with code or a formal technical definition, covers everything in one long multi-section answer, asks the student's age, or ends with several questions at once.
