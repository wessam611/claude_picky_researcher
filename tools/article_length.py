#!/usr/bin/env python3
"""Measure an article's length and map it to an effort tier for the study pipeline.

Accepts a local file path or an http(s) URL. Stdlib only.

Usage:
    python3 tools/article_length.py <path-or-url> [--save-to FILE] [--quiet]

Output: one JSON object on stdout, e.g.
    {"source": "...", "kind": "url", "words": 4210, "sentences": 187,
     "reading_time_min": 18, "tier": "medium", "effort": "medium",
     "chunking": null, "cached_to": "inputs/articles/_cache/foo.txt",
     "images": [{"url": "...", "alt": "...", "caption": "..."}]}

For HTML sources, `images` lists the article's own figures (absolute URLs, icons and
data URIs filtered out) so summaries can reuse them via tools/save_images.py.

Tiers: short < 1500 words -> low effort; medium < 5000 -> medium;
long <= 12000 -> high; xlong > 12000 -> high + chunking advice.
"""

import argparse
import json
import math
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin
from urllib.request import Request, urlopen

WORDS_PER_MINUTE = 230
PDF_WORDS_PER_PAGE = 450  # rough estimate; PDFs are not text-extracted here

TIERS = [  # (max_words, tier, effort)
    (1500, "short", "low"),
    (5000, "medium", "medium"),
    (12000, "long", "high"),
    (math.inf, "xlong", "high"),
]
CHUNK_TARGET_WORDS = 8000


class _TextExtractor(HTMLParser):
    SKIP = {"script", "style", "nav", "header", "footer", "aside", "noscript", "svg", "form"}
    BLOCK = {"p", "div", "li", "br", "tr", "h1", "h2", "h3", "h4", "h5", "h6",
             "section", "article", "blockquote", "pre"}

    MAX_IMAGES = 40

    def __init__(self, base_url=""):
        super().__init__(convert_charrefs=True)
        self._skip_depth = 0
        self._base = base_url
        self._in_figcaption = False
        self._caption_buf = []
        self.parts = []
        self.images = []

    def _add_image(self, attrs):
        a = dict(attrs)
        src = (a.get("src") or "").strip()
        if not src or src.startswith("data:") or len(self.images) >= self.MAX_IMAGES:
            return
        try:  # skip tracking pixels and icons when dimensions are declared
            w = int(re.sub(r"\D", "", a.get("width", "")) or 9999)
            h = int(re.sub(r"\D", "", a.get("height", "")) or 9999)
            if w <= 40 and h <= 40:
                return
        except ValueError:
            pass
        url = urljoin(self._base, src) if self._base else src
        self.images.append({"url": url, "alt": (a.get("alt") or "").strip(), "caption": ""})

    def handle_starttag(self, tag, attrs):
        if tag in self.SKIP:
            self._skip_depth += 1
        elif tag == "img" and self._skip_depth == 0:
            self._add_image(attrs)
        elif tag == "figcaption":
            self._in_figcaption = True
            self._caption_buf = []
        elif tag in self.BLOCK:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in self.SKIP and self._skip_depth > 0:
            self._skip_depth -= 1
        elif tag == "figcaption":
            self._in_figcaption = False
            caption = re.sub(r"\s+", " ", "".join(self._caption_buf)).strip()
            if caption and self.images and not self.images[-1]["caption"]:
                self.images[-1]["caption"] = caption[:300]
        elif tag in self.BLOCK:
            self.parts.append("\n")

    def handle_data(self, data):
        if self._in_figcaption:
            self._caption_buf.append(data)
        if self._skip_depth == 0:
            self.parts.append(data)

    def text(self):
        raw = "".join(self.parts)
        lines = [re.sub(r"[ \t]+", " ", ln).strip() for ln in raw.splitlines()]
        return re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()


def html_to_text(html: str, base_url: str = "") -> tuple[str, list]:
    p = _TextExtractor(base_url)
    p.feed(html)
    return p.text(), p.images


def fetch_url(url: str) -> tuple[str, list]:
    req = Request(url, headers={"User-Agent": "Mozilla/5.0 (study-assistant length tool)"})
    with urlopen(req, timeout=30) as resp:
        charset = resp.headers.get_content_charset() or "utf-8"
        body = resp.read().decode(charset, errors="replace")
    ctype = ""
    try:
        ctype = resp.headers.get_content_type()
    except Exception:
        pass
    if "html" in ctype or re.search(r"<\s*(html|body|p|div)\b", body[:4000], re.I):
        return html_to_text(body, base_url=url)
    return body, []


def read_file(path: Path) -> tuple[str, list, dict]:
    """Return (text, images, extra_info). PDFs get a page-based word estimate."""
    if path.suffix.lower() == ".pdf":
        raw = path.read_bytes()
        pages = max(1, raw.count(b"/Type /Page") - raw.count(b"/Type /Pages")) or 1
        est_words = pages * PDF_WORDS_PER_PAGE
        return "", [], {"pdf_pages": pages, "estimated_words": est_words,
                        "note": "PDF: word count estimated from page count; "
                                "have the miner read the PDF directly."}
    text = path.read_text(encoding="utf-8", errors="replace")
    if path.suffix.lower() in {".html", ".htm"} or re.search(r"<\s*html\b", text[:2000], re.I):
        return (*html_to_text(text), {})
    return text, [], {}


def classify(words: int):
    for max_words, tier, effort in TIERS:
        if words < max_words or max_words is math.inf:
            return tier, effort
    return "xlong", "high"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("source", help="article file path or http(s) URL")
    ap.add_argument("--save-to", metavar="FILE",
                    help="save the extracted plain text to FILE (creates parent dirs)")
    ap.add_argument("--quiet", action="store_true", help="suppress warnings on stderr")
    args = ap.parse_args()

    extra = {}
    if re.match(r"^https?://", args.source, re.I):
        kind = "url"
        try:
            text, images = fetch_url(args.source)
        except Exception as e:
            print(json.dumps({"error": f"fetch failed: {e}", "source": args.source}))
            return 1
    else:
        kind = "file"
        path = Path(args.source).expanduser()
        if not path.exists():
            print(json.dumps({"error": "file not found", "source": str(path)}))
            return 1
        text, images, extra = read_file(path)

    words = extra.get("estimated_words") or len(re.findall(r"\S+", text))
    sentences = len(re.findall(r"[.!?](?:\s|$)", text)) or (1 if words else 0)
    tier, effort = classify(words)

    chunking = None
    if tier == "xlong":
        n = math.ceil(words / CHUNK_TARGET_WORDS)
        chunking = {"recommended_chunks": n,
                    "approx_words_per_chunk": math.ceil(words / n),
                    "advice": f"dispatch {n} article-miner calls, one per chunk, then merge"}

    cached_to = None
    if args.save_to:
        if text:
            out = Path(args.save_to).expanduser()
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(text, encoding="utf-8")
            cached_to = str(out)
        elif not args.quiet:
            print("warning: no extractable text to save (PDF?)", file=sys.stderr)

    print(json.dumps({
        "source": args.source,
        "kind": kind,
        "words": words,
        "sentences": sentences,
        "reading_time_min": max(1, round(words / WORDS_PER_MINUTE)),
        "tier": tier,
        "effort": effort,
        "chunking": chunking,
        "cached_to": cached_to,
        "images": images,
        **extra,
    }, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
