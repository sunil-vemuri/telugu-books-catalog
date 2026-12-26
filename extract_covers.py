#!/usr/bin/env python3
"""Extract genuine illustrated/color book cover thumbnails across all cached PDFs.

Two-pass pipeline:
1. Computes quantized 12x16 perceptual RGB fingerprints on front pages (pages 1-8)
   across all cached PDFs to automatically identify and exclude repeated boilerplate
   (Free Gurukul covers/posters/disclaimers, Vivekananda quote pages, DLI/Archive/
   Mohan/Dwarkadheesh/TeluguBhakti/Geetadeeksha source pages).
2. Evaluates each book's first real non-boilerplate page for genuine illustrated
   cover artwork (rich color + non-white coverage + portrait aspect ratio, excluding
   plain B&W scans, contact/bio cards, and dense text-only pages).
3. Saves crisp 240px-wide JPEG thumbnails to `covers/<catalog_no>.jpg`, writes
   `real_covers.json`, and builds contact sheets in `frontmatter/cover_review/`
   for fast visual QA.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import time
from collections import Counter
from pathlib import Path
from typing import Any

import pymupdf

PROJECT_DIR = Path(__file__).resolve().parent
CATALOG_JSON = PROJECT_DIR / "telugu_books_catalog.json"
PDF_DIR = PROJECT_DIR / "pdfs"
COVERS_DIR = PROJECT_DIR / "covers"
COVERS_META = PROJECT_DIR / "real_covers.json"
REVIEW_DIR = PROJECT_DIR / "frontmatter" / "cover_review"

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
    "phone no.",
    "former registrar",
)


def page_sig_and_stats(page: pymupdf.Page) -> tuple[str, str, dict[str, float]]:
    tw = max(1.0, page.rect.width)
    th = max(1.0, page.rect.height)
    # 12x16 RGB fingerprint (4-bit quantized) + 8x10 coarse fingerprint (3-bit)
    # to catch slightly re-scaled Vivekananda / Free Gurukul boilerplate too
    small = page.get_pixmap(matrix=pymupdf.Matrix(12.0 / tw, 16.0 / th), alpha=False)
    sig_fine = hashlib.md5(bytes((b >> 4) for b in small.samples)).hexdigest()[:12]

    tiny = page.get_pixmap(matrix=pymupdf.Matrix(8.0 / tw, 10.0 / th), alpha=False)
    sig_coarse = hashlib.md5(bytes((b >> 5) for b in tiny.samples)).hexdigest()[:12]

    # Fast color & visual fill metrics
    pix = page.get_pixmap(matrix=pymupdf.Matrix(0.18, 0.18), alpha=False)
    s = pix.samples
    cpx = 0
    non_white = 0
    orange_px = 0
    tpx = 0
    for i in range(0, len(s) - 2, 18):
        r, g, b = s[i], s[i + 1], s[i + 2]
        if max(r, g, b) - min(r, g, b) > 30:
            cpx += 1
        if r < 235 or g < 235 or b < 235:
            non_white += 1
        # Vivekananda saffron robe signature (high R, medium G, low B)
        if r > 180 and 60 < g < 155 and b < 70:
            orange_px += 1
        tpx += 1
    tpx = max(1, tpx)
    return sig_fine, sig_coarse, {
        "color_ratio": cpx / tpx,
        "non_white": non_white / tpx,
        "orange_ratio": orange_px / tpx,
    }


def build_review_sheets(found: list[dict[str, Any]], per_sheet: int = 36) -> list[str]:
    """Create 6x6 thumbnail contact sheets so extracted covers can be visually QA'd in seconds."""
    REVIEW_DIR.mkdir(parents=True, exist_ok=True)
    for old in REVIEW_DIR.glob("covers_sheet_*.png"):
        old.unlink()
    sheets = []
    cols, rows = 6, 6
    cw, ch = 150, 215
    for si in range(0, len(found), per_sheet):
        chunk = found[si : si + per_sheet]
        doc = pymupdf.open()
        pg = doc.new_page(width=cols * cw, height=rows * ch)
        pg.draw_rect(pg.rect, fill=(0.94, 0.93, 0.91))
        for idx, item in enumerate(chunk):
            ri, ci = divmod(idx, cols)
            x0, y0 = ci * cw + 8, ri * ch + 20
            rect = pymupdf.Rect(x0, y0, x0 + cw - 16, y0 + ch - 26)
            pg.draw_rect(rect, color=(0.7, 0.7, 0.7), fill=(1, 1, 1))
            pg.insert_image(rect, filename=str(PROJECT_DIR / item["path"]), keep_proportion=True)
            pg.insert_text((x0, y0 - 5), f"#{item['catalog_no']} p{item['page']}", fontsize=9, color=(0.1, 0.1, 0.1))
        out = REVIEW_DIR / f"covers_sheet_{si // per_sheet + 1:02d}.png"
        doc[0].get_pixmap(dpi=120).save(str(out))
        doc.close()
        sheets.append(str(out))
    return sheets


def main() -> None:
    parser = argparse.ArgumentParser(description="Extract genuine illustrated cover thumbnails from cached PDFs.")
    parser.add_argument("--category", type=str, default="all", help="English category name or 'all'")
    parser.add_argument("--min-color", type=float, default=0.22, help="Min color pixel ratio (default: 0.22)")
    parser.add_argument("--min-fill", type=float, default=0.30, help="Min non-white pixel ratio (default: 0.30)")
    args = parser.parse_args()

    books = json.loads(CATALOG_JSON.read_text(encoding="utf-8"))
    if args.category.lower() != "all":
        books = [b for b in books if b["category_en"].lower() == args.category.lower()]

    COVERS_DIR.mkdir(exist_ok=True)
    t0 = time.monotonic()

    # Pass 1: Fingerprints on pages 0..6 across all target PDFs
    fine_counts: Counter[str] = Counter()
    coarse_counts: Counter[str] = Counter()
    book_scans: dict[int, list[tuple[int, str, str, dict[str, float], bool, bool, int]]] = {}

    scanned = 0
    for b in books:
        no = b["catalog_no"]
        pdf_path = PDF_DIR / f"{no:04d}_{b['drive_id']}.pdf"
        if not pdf_path.exists():
            continue
        try:
            doc = pymupdf.open(pdf_path)
            entries = []
            for idx in range(min(7, len(doc))):
                pg = doc[idx]
                sf, sc, st = page_sig_and_stats(pg)
                txt = pg.get_text("text").lower()
                has_bp = any(m in txt for m in BOILERPLATE_TEXT_MARKERS)
                is_land = pg.rect.width > pg.rect.height * 1.15
                n_imgs = len(pg.get_images())
                fine_counts[sf] += 1
                coarse_counts[sc] += 1
                entries.append((idx, sf, sc, st, has_bp, is_land, n_imgs))
            book_scans[no] = entries
            doc.close()
        except Exception:
            continue
        scanned += 1
        if scanned % 400 == 0 or scanned == len(books):
            print(f"  Pass 1 scanned {scanned}/{len(books)} PDFs ({time.monotonic() - t0:.1f}s)", flush=True)

    # Boilerplate signatures: fine seen >= 2 times, or coarse seen >= 4 times
    rep_fine = {s for s, c in fine_counts.items() if c >= 2}
    rep_coarse = {s for s, c in coarse_counts.items() if c >= 4}
    print(f"Boilerplate fingerprints detected: fine={len(rep_fine)}, coarse={len(rep_coarse)}", flush=True)

    # Pass 2: Extract genuine illustrated covers
    existing: dict[str, str] = {}
    if COVERS_META.exists() and args.category.lower() != "all":
        existing = json.loads(COVERS_META.read_text(encoding="utf-8"))

    found: list[dict[str, Any]] = []
    for b in books:
        no = b["catalog_no"]
        entries = book_scans.get(no)
        if not entries:
            continue

        # Find first non-boilerplate, non-blank page
        first_real = None
        for idx, sf, sc, st, has_bp, is_land, n_imgs in entries:
            if idx == 0 and (sf in rep_fine or sc in rep_coarse or has_bp or st["color_ratio"] > 0.45):
                continue
            if sf in rep_fine or sc in rep_coarse or has_bp:
                continue
            # Catch slightly rescaled Vivekananda saffron quote page on pages 2..6
            if idx <= 5 and st["orange_ratio"] > 0.08 and 0.18 <= st["color_ratio"] <= 0.34 and st["non_white"] < 0.80:
                continue
            if st["non_white"] < 0.02:
                continue
            first_real = (idx, sf, sc, st, is_land, n_imgs)
            break

        if not first_real:
            continue

        idx, sf, sc, st, is_land, n_imgs = first_real
        if is_land:
            continue
        if st["color_ratio"] < args.min_color or st["non_white"] < args.min_fill:
            continue
        # Must have at least one image or high visual fill (avoids colored-text-only pages)
        if n_imgs == 0 and st["non_white"] < 0.55:
            continue

        pdf_path = PDF_DIR / f"{no:04d}_{b['drive_id']}.pdf"
        try:
            doc = pymupdf.open(pdf_path)
            pg = doc[idx]
            scale = 240.0 / max(pg.rect.width, 1.0)
            pix = pg.get_pixmap(matrix=pymupdf.Matrix(scale, scale), alpha=False)
            out_jpg = COVERS_DIR / f"{no}.jpg"
            pix.save(str(out_jpg), jpg_quality=82)
            sz = out_jpg.stat().st_size
            doc.close()
            rel = f"covers/{no}.jpg"
            existing[str(no)] = rel
            found.append({
                "catalog_no": no,
                "category_en": b["category_en"],
                "english_title": b["english_title"],
                "page": idx + 1,
                "path": rel,
                "bytes": sz,
                "cr": round(st["color_ratio"], 3),
                "nw": round(st["non_white"], 3),
            })
        except Exception:
            continue

    # Prune any orphaned JPGs in covers/ when running full-catalog scan
    if args.category.lower() == "all":
        keep_files = {Path(p).name for p in existing.values()}
        for f in COVERS_DIR.glob("*.jpg"):
            if f.name not in keep_files:
                f.unlink()

    COVERS_META.write_text(json.dumps(existing, indent=2, sort_keys=True), encoding="utf-8")
    sheets = build_review_sheets(found, per_sheet=36)
    total_kb = sum(item["bytes"] for item in found) / 1024.0
    by_cat = Counter(item["category_en"] for item in found)

    print(f"\nDone in {time.monotonic() - t0:.1f}s:")
    print(f"  Genuine illustrated covers found: {len(found)} / {scanned} ({100*len(found)/max(1,scanned):.1f}%)")
    print(f"  Total thumbnail size:             {total_kb/1024:.2f} MB ({total_kb/max(1,len(found)):.1f} KB avg)")
    print(f"  Review contact sheets generated:  {len(sheets)}")
    print("  Top categories with real covers:")
    for cat, cnt in by_cat.most_common(12):
        print(f"    {cnt:3d}  {cat}")


if __name__ == "__main__":
    main()
