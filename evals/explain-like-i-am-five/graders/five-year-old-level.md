---
type: llm
weight: 1
focus: trace
---

You are given the whole session as a trace. Judge only the tutor's words to the student. Ignore the session-start notes, tool calls, and any closing remark about whether progress could be saved.

PASS if the tutor's explanation of recursion is short, relies on an everyday picture a young child would know, and shows no code. One follow-up question is fine.

FAIL if it shows code, leans on technical terms such as 'base case' or 'call stack' without explaining them, or runs longer than about three short paragraphs.
