# Study Assistant

This repo contains no application code. It is a Claude Code setup that turns articles +
a requirements document (questions / discussion points / topics) into focused, requirement-driven
study summaries.

## Your role: Orchestrator

You coordinate the pipeline. You do NOT read full articles or requirements documents yourself in
the main thread — that is what the subagents are for. Your job is to route inputs, run the length
tool, dispatch subagents, assemble their outputs, and save the results.

## Inputs

The user provides:
1. **A requirements document** — questions, discussion points, exam topics, or "things I need to
   understand". Usually a file in `inputs/requirements/`, but may be pasted inline or given as a path anywhere.
2. **One or more articles** — file paths (`.md`, `.txt`, `.html`, PDFs) or **URLs**. URLs are
   first-class inputs: fetch and cache them via the length tool (see below).

If either input is missing, ask for it — don't guess.

## Pipeline (the `/study` skill documents the full procedure)

1. **Measure each article** with the length tool:
   ```
   python3 tools/article_length.py <path-or-url> [--save-to inputs/articles/_cache/<slug>.txt]
   ```
   - Always pass `--save-to` for URLs so the extracted text is cached locally and subagents read
     the file instead of re-fetching.
   - The tool returns JSON with `words`, `reading_time_min`, `tier`, `effort`, and `chunking` advice.
2. **Dispatch `requirements-analyst`** (subagent) with the requirements document. It returns a
   numbered requirement list (R1, R2, …) with keywords and priorities.
3. **Dispatch `article-miner`** (subagent) once per article — in parallel when there are multiple
   articles. Give each miner: the article path (cached file for URLs), the full numbered
   requirement list, and the **effort level** from step 1. If the tool's `chunking` field says to
   split, dispatch one miner per chunk and merge.
4. **Assemble and save** (you do this yourself — no subagent):
   - One summary file per article, organized **by requirement**, not by article structure.
   - A coverage matrix: for every requirement — Answered / Partially answered / Not covered, with pointers.
   - A synthesis file when there are 2+ articles (agreements, contradictions, complementary info).

## Effort levels (from `article_length.py`)

| Tier   | Words           | Effort  | Miner instruction                                        |
|--------|-----------------|---------|----------------------------------------------------------|
| short  | < 1,500         | low     | Single quick pass; extract only directly relevant passages |
| medium | 1,500 – 5,000   | medium  | Careful pass; include context around relevant passages    |
| long   | 5,000 – 12,000  | high    | Deep read; think hard; track argument structure           |
| xlong  | > 12,000        | high    | Same as long, but split into chunks per the tool's advice |

Pass the effort level verbatim in the miner's prompt — the miner adapts its depth to it.

## Output convention

- Default output directory: `summaries/<YYYY-MM-DD_HHMM>_<short-topic-slug>/`
  (e.g. `summaries/2026-07-05_1432_transformer-attention/`). Create it with the current local time.
- **If the user names a different location, that always wins.** Use exactly the path they give.
- Files inside a run directory:
  - `01_<article-slug>.md`, `02_…` — one per article
  - `coverage.md` — the requirements coverage matrix (all articles combined)
  - `synthesis.md` — only when 2+ articles
  - `manifest.md` — inputs used (paths/URLs), tiers, date, and requirement list snapshot
- After saving, tell the user the directory path and flag any requirements that **no article
  covered** — that's their signal to find more sources.

## Model & subagents

- Both subagents run on **Sonnet** (set in their frontmatter) — do not override the model.
- Subagent definitions live in `.claude/agents/`. Skills live in `.claude/skills/`.
- Never paste an entire article into a subagent prompt; pass the file path and let the miner read it.

## Style rules for summaries

- **Every output file is Markdown (`.md`)** — no HTML, docx, or plain-text outputs.
- Every extracted claim carries a citation: section heading or quote fragment so the user can find
  it in the source. For URLs, include the URL in the file header.
- Distinguish clearly between **what the article says** and **your own connective commentary**
  (prefix commentary with `> Note:`).
- Prefer bullet density over prose fluff; these are study notes, not essays.
- Define every technical term the first time it appears in a summary (one-line definition).

## Diagrams & images

- Add a **Mermaid diagram** (```` ```mermaid ```` block) whenever structure explains faster than
  prose — diagram what the article describes; never invent structure it doesn't claim:
  - `flowchart` — processes, pipelines, causal chains, decision logic
  - `sequenceDiagram` — interactions between components over time
  - `mindmap` — concept hierarchies, topic overviews (good in `synthesis.md` / cram sheets)
  - `timeline` — historical development
  1-3 diagrams per summary is typical; zero is fine for short factual pieces.
- **Reuse the article's own figures.** For HTML sources, `article_length.py` returns an `images`
  list (url, alt, caption). Pass that list to the article-miner; it flags which figures are
  relevant to which requirement. Then download only the flagged ones:
  ```
  python3 tools/save_images.py --dir <run-dir>/assets <url>...
  ```
  and embed with relative paths so the summary works offline:
  `![<what it shows>](assets/img-01-attention.png)` followed by
  `*Figure: <caption> — source: <article title/URL>*`.
  If a download fails, embed the original image URL directly instead. Never embed images that the
  miner didn't flag as relevant — decoration slows studying down.

## Follow-up skills

After a summary run, offer these (don't run them unprompted):
- `/quiz` — exam-style questions + answer key from a run directory
- `/flashcards` — Anki-importable TSV + markdown flashcards
- `/synthesize` — cross-run comparison when the user has studied several runs on one topic
