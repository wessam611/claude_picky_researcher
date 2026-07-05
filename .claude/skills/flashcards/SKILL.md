---
name: flashcards
description: >
  Generate spaced-repetition flashcards (markdown + Anki-importable TSV) from a study run
  directory produced by /study. Use when the user wants flashcards or Anki cards from their summaries.
argument-hint: "[summary-run-dir] [--terms-only]"
---

# /flashcards — spaced-repetition cards from a study run

Argument: a run directory under `summaries/`. If omitted, use the most recently modified run
directory (`ls -td summaries/*/ | head -1`) and tell the user which one you picked.

## Card-writing rules (these matter more than quantity)

- **Atomic**: one fact/concept per card. Split lists into one card per item plus one "name all N" card.
- **Front is a genuine retrieval cue**, not a fill-in-the-blank of the summary sentence.
- **Back is minimal**: the answer, then at most one line of context and the requirement ID.
- Make reversible pairs for definitions (term → definition AND definition → term).
- Skip anything the coverage matrix marks as not covered — no cards from thin air.
- Aim for roughly 3-8 cards per covered requirement; `--terms-only` restricts to term/definition cards.

## Procedure

1. Read the run's summary files and `coverage.md`.
2. Write cards following the rules above, high-priority requirements first.
3. Save into the same run directory:
   - `flashcards.md` — human-readable: `**Q:** … / **A:** …` grouped by requirement
   - `flashcards.tsv` — Anki-importable: `front<TAB>back<TAB>tag` per line, no header row; tag =
     the topic slug + requirement ID (e.g. `transformers R3`). Escape embedded tabs/newlines with spaces.
4. Report both paths and the card count, and mention: Anki → File → Import → select the .tsv,
   fields separated by tabs.
