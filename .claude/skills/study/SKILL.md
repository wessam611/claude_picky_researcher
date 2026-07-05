---
name: study
description: >
  Run the full study pipeline: extract requirements from a questions/discussion-points document,
  mine one or more articles (paths or URLs) for information relevant to those requirements, and
  save requirement-driven summaries plus a coverage matrix to a timestamped directory. Use whenever
  the user provides study material to summarize against questions or topics.
argument-hint: <requirements-doc> <article-or-url>... [--out <dir>]
---

# /study — requirement-driven article summarization

Arguments: a requirements document (path or pasted text) and one or more articles (paths or URLs).
Optional `--out <dir>` overrides the output location — the user's path always wins over the default.

## Step 1 — Measure every article

For each article, run:

```
python3 tools/article_length.py <path-or-url> [--save-to inputs/articles/_cache/<slug>.txt]
```

- Always use `--save-to` for URLs (pick a short slug from the URL). Miners then read the cached file.
- Record `tier`, `effort`, `chunking`, and the `images` list from the JSON output per article.
- PDF inputs return an estimated word count — pass the original PDF path to the miner.
- If a URL fetch fails (paywall, JS-rendered page), tell the user and ask for a saved copy; don't
  silently skip the article.

## Step 2 — Extract requirements

Dispatch the `requirements-analyst` subagent with the requirements document path (or pasted text).
Keep its returned numbered list (R1, R2, …) verbatim — it is the contract for every later step.
Relay any ambiguity notes from its output to the user at the end.

## Step 3 — Mine the articles

Dispatch one `article-miner` subagent per article, **in parallel** when there are several.
Each miner prompt must contain:
- the article path (cached text for URLs, original path otherwise) and, for URLs, the original URL
  for citation purposes;
- the full numbered requirement list from Step 2;
- the effort level from Step 1, stated explicitly ("Effort: high — deep read…");
- the article's `images` list from Step 1 (if any), so the miner can flag relevant figures and
  diagram opportunities;
- for `xlong` articles: the chunk assignment from the tool's chunking advice (one miner per chunk;
  merge the chunk extractions yourself afterwards).

## Step 4 — Assemble outputs

Create the run directory: `summaries/<YYYY-MM-DD_HHMM>_<topic-slug>/` (use `date +%Y-%m-%d_%H%M`),
or the user's `--out` path.

All output files are Markdown. Before writing summaries, handle visuals:

- **Article figures**: collect the miners' "Relevant figures" lists and download them in one call
  per run: `python3 tools/save_images.py --dir <run-dir>/assets <url>...`. Embed each at the point
  in the summary where its requirement is discussed:
  `![what it shows](assets/img-NN-….ext)` + `*Figure: <caption> — source: <article>*`.
  If a download errored, embed the original URL instead. Skip figures no miner flagged.
- **Mermaid diagrams**: use the miners' "Diagram opportunities" sections (plus your own judgment
  per the CLAUDE.md rules) to draw flowcharts/sequence diagrams/mindmaps/timelines using the
  article's own terminology.

Write:
1. `NN_<article-slug>.md` per article — organized **by requirement** (one section per Rn the
   article covers), each point with its `[loc: …]` citation, with embedded figures and Mermaid
   diagrams where they aid understanding, then Bonus finds and Source quality notes.
   Header: title, source path/URL, date, tier/effort used.
2. `coverage.md` — matrix of requirements × articles with Full / Partial / — cells, then a
   **Gaps** section listing requirements no article covered, and a **Best source per requirement** line.
3. `synthesis.md` (only if 2+ articles) — where sources agree, where they contradict (quote both
   sides), and what each uniquely contributes.
4. `manifest.md` — inputs (paths/URLs), tool measurements, requirement list snapshot, run date.

## Step 5 — Report

Tell the user: the output directory, a 3-5 bullet TLDR of the strongest findings, the uncovered
requirements (their cue to find more sources), and offer `/quiz` and `/flashcards` on this run.
