# Study Assistant

A Claude Code setup (no application code) that turns articles + a list of questions/discussion
points into focused study summaries, quizzes, and flashcards. Everything is driven by what YOU
need to learn — articles are mined against your requirements, not summarized generically.

## Quick start

```
cd ~/src/Study
claude
> /study inputs/requirements/my-questions.md https://example.com/some-article path/to/paper.pdf
```

Outputs land in `summaries/<date_time>_<topic>/` (or tell Claude where to save them).

## How it works

```
you ──▶ orchestrator (CLAUDE.md)
          │  1. tools/article_length.py  → words, tier, effort (handles files AND URLs)
          │  2. requirements-analyst     → numbered requirement list R1..Rn   [Sonnet]
          │  3. article-miner ×N (parallel, effort-scaled per article length) [Sonnet]
          └▶ 4. assembles per-article summaries + coverage matrix + synthesis
```

## Layout

| Path | Purpose |
|---|---|
| `CLAUDE.md` | Orchestrator instructions (pipeline, effort ladder, output rules) |
| `.claude/agents/requirements-analyst.md` | Subagent: requirements doc → structured topic list |
| `.claude/agents/article-miner.md` | Subagent: article → extraction mapped to requirements |
| `.claude/skills/study/` | `/study` — the main pipeline |
| `.claude/skills/quiz/` | `/quiz` — exam-style self-test + answer key from a run |
| `.claude/skills/flashcards/` | `/flashcards` — markdown + Anki-importable TSV cards |
| `.claude/skills/synthesize/` | `/synthesize` — master sheet across multiple runs |
| `tools/article_length.py` | Length/complexity → effort tier; fetches & caches URLs, extracts figure list (stdlib only) |
| `tools/save_images.py` | Downloads flagged article figures into a run's `assets/` dir |
| `inputs/requirements/` | Your question/topic documents (see the example file) |
| `inputs/articles/` | Local articles; `_cache/` holds extracted text from URLs |
| `summaries/` | Timestamped output runs |

## Skills

- **`/study <requirements> <articles...> [--out dir]`** — Markdown summaries organized by
  requirement, with citations, Mermaid diagrams where structure helps, the article's own figures
  (downloaded into the run's `assets/` for offline use), a coverage matrix (what got answered,
  what didn't), and cross-article synthesis.
- **`/quiz [run-dir] [--n 15] [--hard]`** — questions grounded only in what was actually covered;
  answer key cites the passage to reread on a miss.
- **`/flashcards [run-dir]`** — atomic cards; `flashcards.tsv` imports straight into Anki.
- **`/synthesize <run-dirs...>`** — merges runs on one topic: reconciled conflicts, remaining
  gaps as a "read next" list, and a one-page cram sheet.

## Notes

- Articles can be `.md`/`.txt`/`.html` files, PDFs, or URLs. Paywalled/JS-heavy pages may fail to
  fetch — save the page yourself and pass the file.
- Subagents run on Sonnet; extraction depth scales with article length (short → quick pass,
  long → deep read, very long → chunked across parallel miners).
