---
name: quiz
description: >
  Generate an exam-style self-test quiz (with a separate answer key) from a study run directory
  produced by /study. Use when the user wants to test themselves on material they summarized.
argument-hint: "[summary-run-dir] [--n <count>] [--hard]"
---

# /quiz — self-test from a study run

Argument: a run directory under `summaries/`. If omitted, use the most recently modified run
directory (`ls -td summaries/*/ | head -1`) and tell the user which one you picked.

## Procedure

1. Read the run's summary files and `coverage.md`.
2. Generate questions grounded ONLY in the summarized material — never quiz on gaps the sources
   didn't cover (check `coverage.md`). Default 10 questions, or `--n <count>`.
3. Mix of formats, weighted toward high-priority requirements:
   - recall ("Define…", "State the three…")
   - understanding ("Explain why…", "What would happen if…")
   - comparison/application when the material supports it
   - with `--hard`: emphasize application, edge cases, and "the article claims X — what evidence
     does it give?" questions
4. Save into the same run directory:
   - `quiz.md` — questions only, numbered, with the requirement ID each tests (e.g. `[tests R3]`)
   - `quiz_answers.md` — answers with the source citation from the summary, so a wrong answer
     points straight back to the passage to reread
5. Report the file paths and suggest a routine: attempt `quiz.md` cold, then check `quiz_answers.md`
   and reread only the cited passages for misses.
