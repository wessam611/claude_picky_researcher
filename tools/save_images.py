#!/usr/bin/env python3
"""Download selected article images into a study run's assets directory.

Usage:
    python3 tools/save_images.py --dir summaries/<run>/assets <image-url>...

Prints a JSON list mapping each URL to its saved local path (or an error).
Non-image responses and files over 15 MB are rejected. Stdlib only.
"""

import argparse
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import Request, urlopen

MAX_BYTES = 15 * 1024 * 1024
EXT_FOR = {
    "image/jpeg": ".jpg", "image/png": ".png", "image/gif": ".gif",
    "image/webp": ".webp", "image/svg+xml": ".svg", "image/avif": ".avif",
    "image/tiff": ".tiff", "image/bmp": ".bmp",
}


def slug_from_url(url: str) -> str:
    name = Path(urlparse(url).path).stem
    return re.sub(r"[^A-Za-z0-9._-]+", "-", name).strip("-").lower()[:40] or "image"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--dir", required=True, help="assets directory to save into")
    ap.add_argument("urls", nargs="+", help="image URLs to download")
    args = ap.parse_args()

    outdir = Path(args.dir).expanduser()
    outdir.mkdir(parents=True, exist_ok=True)

    results = []
    for i, url in enumerate(args.urls, 1):
        try:
            req = Request(url, headers={"User-Agent": "Mozilla/5.0 (study-assistant image tool)"})
            with urlopen(req, timeout=30) as resp:
                ctype = resp.headers.get_content_type()
                if not ctype.startswith("image/"):
                    results.append({"url": url, "error": f"not an image (content-type {ctype})"})
                    continue
                data = resp.read(MAX_BYTES + 1)
            if len(data) > MAX_BYTES:
                results.append({"url": url, "error": "larger than 15 MB, skipped"})
                continue
            ext = EXT_FOR.get(ctype) or Path(urlparse(url).path).suffix or ".img"
            path = outdir / f"img-{i:02d}-{slug_from_url(url)}{ext}"
            path.write_bytes(data)
            results.append({"url": url, "saved": str(path)})
        except Exception as e:
            results.append({"url": url, "error": str(e)})

    print(json.dumps(results, indent=2))
    return 0 if all("saved" in r for r in results) else 1


if __name__ == "__main__":
    sys.exit(main())
