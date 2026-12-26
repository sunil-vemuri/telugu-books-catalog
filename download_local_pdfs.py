#!/usr/bin/env python3
"""Resumable local downloader for all 3,446 Telugu books into pdfs/ (gitignored).

Downloads public Google Drive PDFs into `pdfs/<catalog_no:04d>_<drive_id>.pdf`,
skipping any already-cached valid PDF. Designed as a disposable local working
cache during UI/metadata development—delete `pdfs/` anytime to reclaim 47 GB
once your Google Drive archive is complete.
"""

from __future__ import annotations

import argparse
import json
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any

PROJECT_DIR = Path(__file__).resolve().parent
CATALOG_JSON = PROJECT_DIR / "telugu_books_catalog.json"
PDF_DIR = PROJECT_DIR / "pdfs"
STATUS_JSON = PROJECT_DIR / "download_status.json"

UA = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)


def is_valid_cached_pdf(path: Path) -> bool:
    if not path.exists() or path.stat().st_size < 1024:
        return False
    try:
        with path.open("rb") as f:
            return f.read(4) == b"%PDF"
    except OSError:
        return False


def download_one(book: dict[str, Any], timeout: float) -> dict[str, Any]:
    no = book["catalog_no"]
    fid = book["drive_id"]
    out_path = PDF_DIR / f"{no:04d}_{fid}.pdf"
    if is_valid_cached_pdf(out_path):
        return {"catalog_no": no, "status": "cached", "bytes": out_path.stat().st_size}

    urls = [
        f"https://drive.usercontent.google.com/download?id={fid}&export=download&confirm=t",
        f"https://drive.google.com/uc?export=download&confirm=t&id={fid}",
    ]
    tmp_path = out_path.with_suffix(".pdf.part")
    last_err = ""
    for url in urls:
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                first_chunk = resp.read(65536)
                if not first_chunk.startswith(b"%PDF"):
                    last_err = f"Non-PDF response ({len(first_chunk)}B)"
                    continue
                total = len(first_chunk)
                with tmp_path.open("wb") as f:
                    f.write(first_chunk)
                    while True:
                        chunk = resp.read(262144)
                        if not chunk:
                            break
                        f.write(chunk)
                        total += len(chunk)
            tmp_path.replace(out_path)
            return {"catalog_no": no, "status": "downloaded", "bytes": total}
        except Exception as e:
            last_err = f"{type(e).__name__}: {e}"
            if tmp_path.exists():
                try:
                    tmp_path.unlink()
                except OSError:
                    pass
    return {"catalog_no": no, "status": "failed", "error": last_err}


def main() -> None:
    parser = argparse.ArgumentParser(description="Resumable local PDF cache downloader.")
    parser.add_argument("--category", type=str, default="all", help="English category name or 'all'")
    parser.add_argument("--workers", type=int, default=8, help="Concurrent downloads (default: 8)")
    parser.add_argument("--timeout", type=float, default=90.0, help="Per-file timeout seconds (default: 90)")
    args = parser.parse_args()

    books = json.loads(CATALOG_JSON.read_text(encoding="utf-8"))
    if args.category.lower() != "all":
        books = [b for b in books if b["category_en"].lower() == args.category.lower()]

    PDF_DIR.mkdir(exist_ok=True)
    already = sum(1 for b in books if is_valid_cached_pdf(PDF_DIR / f"{b['catalog_no']:04d}_{b['drive_id']}.pdf"))
    total_mb = sum(b["size_mb"] for b in books)
    print(f"Target: {len(books):,} books (~{total_mb/1024:.2f} GB) | Already cached: {already:,} | Workers: {args.workers}", flush=True)

    t0 = time.monotonic()
    downloaded = 0
    cached = 0
    failed: list[dict[str, Any]] = []
    bytes_dl = 0

    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futs = [pool.submit(download_one, b, args.timeout) for b in books]
        done = 0
        for fut in as_completed(futs):
            res = fut.result()
            done += 1
            if res["status"] == "cached":
                cached += 1
            elif res["status"] == "downloaded":
                downloaded += 1
                bytes_dl += res.get("bytes", 0)
            else:
                failed.append(res)
            if done % 50 == 0 or done == len(books):
                elapsed = time.monotonic() - t0
                mb_s = (bytes_dl / (1024 * 1024)) / max(elapsed, 0.1)
                print(
                    f"  [{done:4d}/{len(books)}] cached={cached} downloaded={downloaded} "
                    f"failed={len(failed)} ({bytes_dl/(1024**3):.2f} GB @ {mb_s:.1f} MB/s, {elapsed:.0f}s)",
                    flush=True,
                )

    summary = {
        "completed_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "total": len(books),
        "cached": cached,
        "downloaded": downloaded,
        "failed_count": len(failed),
        "failed": failed,
    }
    STATUS_JSON.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"\nDone in {time.monotonic() - t0:.1f}s: cached={cached}, downloaded={downloaded}, failed={len(failed)}")


if __name__ == "__main__":
    main()
