---
name: synthesize
description: >
  Combine multiple study runs on the same topic into one master study sheet: merged coverage,
  reconciled contradictions, and a single prioritized reading list of remaining gaps. Use when the
  user has run /study several times on one subject and wants the big picture.
argument-hint: <summary-run-dir>... [--out <dir>]
---

# /synthesize — master sheet across study runs

Arguments: two or more run directories under `summaries/`. If the user names a topic instead of
directories, find matching runs by slug (`ls -d summaries/*<topic>*/`) and confirm the set with
the user before proceeding.

## Procedure

1. Read every run's `manifest.md`, `coverage.md`, and summary files.
2. Build a merged requirement list: union of all runs' requirements, merging duplicates that are
   the same question in different words (keep a mapping table of old IDs → merged IDs).
3. Produce the master sheet — organized by merged requirement, each section containing:
   - the consolidated answer, built from the best material across all runs;
   - source attribution per point (article + run, so it stays traceable);
   - **Conflicts**: where sources disagree, present both positions with citations and, if one is
     better evidenced, say so and why;
   - confidence: solid (multiple agreeing sources) / single-source / contested.
4. End with:
   - **Remaining gaps** — merged requirements still uncovered by every run, as a prioritized
     "what to read next" list with suggested search terms;
   - **One-page cram sheet** — the ~15 most exam-critical points in order of importance, opening
     with a Mermaid `mindmap` of the whole topic (merged requirements as branches).
   Reuse figures already downloaded into the source runs' `assets/` dirs where they help — copy
   them into the synthesis run's own `assets/` so it stays self-contained.
5. Save to `summaries/<YYYY-MM-DD_HHMM>_synthesis_<topic-slug>/master.md` (plus `cram.md` for the
   cram sheet) unless `--out` is given — the user's path always wins. Report paths and the top gaps.
