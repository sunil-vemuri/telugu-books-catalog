#!/usr/bin/env python3
"""Check the health of Google Drive book links in telugu_books_catalog.json.

Examples:
  # Quick stratified check across 30 books (default):
  .venv/bin/python check_links.py

  # Check 100 evenly-spaced books:
  .venv/bin/python check_links.py --sample 100

  # Full catalog check (all 3,446 links; uses polite concurrency):
  .venv/bin/python check_links.py --all --workers 6
"""

from __future__ import annotations

import argparse
import json
import time
import urllib.error
import urllib.request
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any

PROJECT_DIR = Path(__file__).resolve().parent
CATALOG_JSON = PROJECT_DIR / "telugu_books_catalog.json"
DEFAULT_REPORT = PROJECT_DIR / "link_health_report.json"

USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)


def check_one(book: dict[str, Any], timeout: float) -> dict[str, Any]:
    """Check whether a Google Drive preview URL is publicly accessible."""
    drive_id = book["drive_id"]
    url = f"https://drive.google.com/file/d/{drive_id}/preview"
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})

    status = "error"
    http_code: int | None = None
    detail = ""

    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            http_code = resp.getcode()
            final_url = resp.geturl()
            body = resp.read(32768).decode("utf-8", errors="ignore").lower()

            if "accounts.google.com" in final_url or "you need access" in body or "request access" in body:
                status = "private"
                detail = "Requires Google sign-in or access permission"
            elif "file you have requested does not exist" in body or "owner's trash" in body or "file is in owner" in body:
                status = "not_found"
                detail = "File missing or in trash"
            elif http_code == 200:
                status = "ok"
            else:
                status = "error"
                detail = f"Unexpected HTTP {http_code}"
    except urllib.error.HTTPError as e:
        http_code = e.code
        if e.code == 404:
            status = "not_found"
            detail = "HTTP 404 Not Found"
        elif e.code in (401, 403):
            status = "private"
            detail = f"HTTP {e.code} Forbidden/Unauthorized"
        elif e.code in (429, 503):
            status = "rate_limited"
            detail = f"HTTP {e.code} Rate limited"
        else:
            status = "error"
            detail = f"HTTP {e.code}"
    except Exception as e:
        status = "error"
        detail = f"{type(e).__name__}: {e}"

    return {
        "catalog_no": book["catalog_no"],
        "category": book["category"],
        "telugu_title": book["telugu_title"],
        "english_title": book["english_title"],
        "drive_id": drive_id,
        "drive_url": book["drive_url"],
        "status": status,
        "http_code": http_code,
        "detail": detail,
    }


def pick_sample(books: list[dict[str, Any]], sample_n: int) -> list[dict[str, Any]]:
    """Pick evenly spaced books across the catalog so all categories are represented."""
    if sample_n >= len(books):
        return books
    step = len(books) / sample_n
    return [books[int(i * step)] for i in range(sample_n)]


def main() -> None:
    parser = argparse.ArgumentParser(description="Check Google Drive link health for the Telugu books catalog.")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--sample", type=int, default=30, help="Number of evenly-spaced books to check (default: 30)")
    group.add_argument("--all", action="store_true", help="Check all books in the catalog")
    parser.add_argument("--workers", type=int, default=8, help="Concurrent worker threads (default: 8)")
    parser.add_argument("--timeout", type=float, default=12.0, help="Per-request timeout in seconds (default: 12)")
    parser.add_argument("--output", type=Path, default=DEFAULT_REPORT, help="Output JSON report path")
    args = parser.parse_args()

    if not CATALOG_JSON.exists():
        raise FileNotFoundError(f"Catalog JSON not found at {CATALOG_JSON}")

    books = json.loads(CATALOG_JSON.read_text(encoding="utf-8"))
    targets = books if args.all else pick_sample(books, args.sample)

    print(f"Checking {len(targets):,} of {len(books):,} Google Drive links (workers={args.workers})...")
    t0 = time.monotonic()

    results: list[dict[str, Any]] = []
    completed = 0
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures = {pool.submit(check_one, b, args.timeout): b for b in targets}
        for fut in as_completed(futures):
            results.append(fut.result())
            completed += 1
            if len(targets) >= 100 and completed % 100 == 0:
                print(f"  checked {completed:,}/{len(targets):,}...")

    results.sort(key=lambda r: r["catalog_no"])
    counts = Counter(r["status"] for r in results)
    elapsed = time.monotonic() - t0

    report = {
        "checked_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "total_catalog_books": len(books),
        "checked_count": len(results),
        "elapsed_seconds": round(elapsed, 2),
        "summary": dict(counts),
        "problem_links": [r for r in results if r["status"] != "ok"],
        "results": results,
    }
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"\n=== Link Health Summary ({elapsed:.1f}s) ===")
    for k in ("ok", "not_found", "private", "rate_limited", "error"):
        if counts.get(k, 0) or k == "ok":
            print(f"  {k:13s}: {counts.get(k, 0)}")

    problems = report["problem_links"]
    if problems:
        print(f"\nProblem links ({len(problems)}):")
        for p in problems[:15]:
            print(f"  #{p['catalog_no']} [{p['status']}] {p['english_title']} ({p['detail']}) -> {p['drive_url']}")
    else:
        print("\nAll checked links returned HTTP 200 and appear publicly viewable!")

    print(f"\nSaved detailed report to {args.output.name}")


if __name__ == "__main__":
    main()
