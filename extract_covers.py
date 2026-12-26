#!/usr/bin/env python3
"""Extract genuine illustrated/color book cover thumbnails from cached PDFs.

Uses a two-pass approach:
1. Scans front pages (pages 1-7) across all available PDFs and computes a fast
   perceptual 8x8 grayscale/color signature so any repeated boilerplate page
   (Free Gurukul template, Guru Parampara, disclaimer, Vivekananda quote,
   DLI/Archive/Mohan/Dwarkadheesh/TeluguBhakti/Geetadeeksha source screenshots)
   is automatically filtered out.
2. For each book, checks the first real non-boilerplate page for genuine
   illustrated cover artwork and saves a lightweight 240px-wide JPEG thumbnail
   in `covers/<catalog_no>.jpg`.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path
from typing import Any

import pymupdf

PROJECT_DIR = Path(__file__).resolve().parent
CATALOG_JSON = PROJECT_DIR / "telugu_books_catalog.json"
PDF_DIR = PROJECT_DIR / "pdfs"
COVERS_DIR = PROJECT_DIR / "covers"
COVERS_META = PROJECT_DIR / "real_covers.json"

BOILERPLATE_TEXT_MARKERS = (
    "freegurukul",
    "9042020123",
    "mohanpublications",
    "dwarkadheeshvastu",
    "telugubhakti.com",
    "geetadeeksha.com",
    "digital library of india",
    "dli.ernet.in",
    "archive.org",
    "all music is also available in cd",
    "shrimad bhagwat geeta",
)


def page_sig_and_stats(page: pymupdf.Page) -> tuple[str, dict[str, float]]:
    # 16x16 tiny RGB render for perceptual boilerplate fingerprint
    tw = max(1.0, page.rect.width)
    th = max(1.0, page.rect.height)
    small = page.get_pixmap(matrix=pymupdf.Matrix(16.0 / tw, 16.0 / th), alpha=False)
    # Quantize to 4-bit per channel so minor compression differences still match
    q = bytes((b >> 4) for b in small.samples)
    sig = hashlib.md5(q).hexdigest()[:12]

    # Medium sample for color/coverage stats
    pix = page.get_pixmap(matrix=pymupdf.Matrix(0.2, 0.2), alpha=False)
    s = pix.samples
    cpx = 0
    non_white = 0
    tpx = 0
    for i in range(0, len(s) - 2, 18):
        r, g, b = s[i], s[i + 1], s[i + 2]
        if max(r, g, b) - min(r, g, b) > 30:
            cpx += 1
        if r < 235 or g < 235 or b < 235:
            non_white += 1
        tpx += 1
    tpx = max(1, tpx)
    return sig, {"color_ratio": cpx / tpx, "non_white": non_white / tpx}


def main() -> None:
    parser = argparse.ArgumentParser(description="Extract genuine illustrated cover thumbnails from cached PDFs.")
    parser.add_argument("--category", type=str, default="Bhagavad Gita", help="Category filter (or 'all')")
    args = parser.parse_args()

    books = json.loads(CATALOG_JSON.read_text(encoding="utf-8"))
    if args.category.lower() != "all":
        books = [b for b in books if b["category_en"].lower() == args.category.lower()]

    # Clean previous covers for this category so stale false positives are removed
    COVERS_DIR.mkdir(exist_ok=True)
    existing: dict[str, str] = {}
    if COVERS_META.exists():
        existing = json.loads(COVERS_META.read_text(encoding="utf-8"))

    # Pass 1: Collect page signatures on pages 0..6 to automatically detect repeated boilerplate
    sig_counts: Counter[str] = Counter()
    book_pages: dict[int, list[tuple[int, str, dict[str, float], bool, bool]]] = {}

    for b in books:
        no = b["catalog_no"]
        pdf_path = PDF_DIR / f"{no:04d}_{b['drive_id']}.pdf"
        if not pdf_path.exists():
            continue
        doc = pymupdf.open(pdf_path)
        entries = []
        for idx in range(min(7, len(doc))):
            pg = doc[idx]
            sig, st = page_sig_and_stats(pg)
            txt = pg.get_text("text").lower()
            has_bp_txt = any(m in txt for m in BOILERPLATE_TEXT_MARKERS)
            is_landscape = pg.rect.width > pg.rect.height * 1.15
            sig_counts[sig] += 1
            entries.append((idx, sig, st, has_bp_txt, is_landscape))
        book_pages[no] = entries
        doc.close()

    # Any page signature appearing on >= 2 books is boilerplate!
    repeated_sigs = {sig for sig, cnt in sig_counts.items() if cnt >= 2}

    # Pass 2: Pick first non-boilerplate page for each book and test if it's an illustrated cover
    found = []
    for b in books:
        no = b["catalog_no"]
        if no not in book_pages:
            continue
        # Clear any prior entry for this book before re-evaluating
        existing.pop(str(no), None)
        old_jpg = COVERS_DIR / f"{no}.jpg"
        if old_jpg.exists():
            old_jpg.unlink()

        entries = book_pages[no]
        # Find first real page after skipping repeated/marked boilerplate
        first_real_idx = None
        for idx, sig, st, has_bp_txt, is_landscape in entries:
            if idx == 0:
                # Page 1 is almost always Free Gurukul template cover (cr > 0.45)
                if sig in repeated_sigs or has_bp_txt or st["color_ratio"] > 0.45:
                    continue
            if sig in repeated_sigs or has_bp_txt:
                continue
            if st["non_white"] < 0.02:
                continue
            first_real_idx = idx
            break

        if first_real_idx is None:
            continue

        # Check first_real_idx for genuine illustrated color artwork
        idx, sig, st, has_bp_txt, is_landscape = entries[first_real_idx]
        if is_landscape:
            continue
        # High color & visual fill = real illustrated book cover (not B&W text scan or plain red-box text)
        is_cover = (st["color_ratio"] >= 0.20 and st["non_white"] >= 0.25)
        if not is_cover:
            continue

        pdf_path = PDF_DIR / f"{no:04d}_{b['drive_id']}.pdf"
        doc = pymupdf.open(pdf_path)
        pg = doc[idx]
        # Skip plain solid-color author bio cards (like #1068 p5 which has mostly plain text + phone number)
        raw_txt = pg.get_text("text").lower()
        if "phone no" in raw_txt or "mobile:" in raw_txt or "former registrar" in raw_txt:
            # Check if next page has a clean illustrated title page instead
            doc.close()
            continue

        scale = 240.0 / max(pg.rect.width, 1.0)
        pix = pg.get_pixmap(matrix=pymupdf.Matrix(scale, scale), alpha=False)
        out_jpg = COVERS_DIR / f"{no}.jpg"
        pix.save(str(out_jpg), jpg_quality=82)
        sz = out_jpg.stat().st_size
        existing[str(no)] = f"covers/{no}.jpg"
        found.append((no, b["english_title"], idx + 1, round(st["color_ratio"], 3), round(st["non_white"], 3), sz))
        doc.close()

    COVERS_META.write_text(json.dumps(existing, indent=2, sort_keys=True), encoding="utf-8")
    print(f"Repeated boilerplate signatures filtered: {len(repeated_sigs)}")
    print(f"Found {len(found)} genuine illustrated covers in {args.category!r}:")
    for no, title, pnum, cr, nw, sz in found:
        print(f"  #{no:4d} (p.{pnum:2d}) cr={cr:.3f} nw={nw:.3f} {sz:6,d}B  {title}")


if __name__ == "__main__":
    main()
