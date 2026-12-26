#!/usr/bin/env python3
"""Download PDFs for a category (or full catalog) and extract real front-matter pages.

Skips Free Gurukul's 4-5 boilerplate front pages and renders compact visual sheets
plus any embedded text layer from the first real pages of each book so grounded
descriptions, authors, and publication details can be extracted accurately.
"""

from __future__ import annotations

import argparse
import json
import re
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any

import pymupdf

PROJECT_DIR = Path(__file__).resolve().parent
CATALOG_JSON = PROJECT_DIR / "telugu_books_catalog.json"
PDF_DIR = PROJECT_DIR / "pdfs"
FM_DIR = PROJECT_DIR / "frontmatter"

UA = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)


def slugify(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_")


def download_pdf(book: dict[str, Any], out_path: Path, timeout: float = 60.0) -> tuple[bool, str]:
    """Download a public Google Drive PDF cleanly (bypassing virus-scan interstitial)."""
    if out_path.exists() and out_path.stat().st_size > 1024:
        with out_path.open("rb") as f:
            if f.read(4) == b"%PDF":
                return True, "cached"

    fid = book["drive_id"]
    urls = [
        f"https://drive.usercontent.google.com/download?id={fid}&export=download&confirm=t",
        f"https://drive.google.com/uc?export=download&confirm=t&id={fid}",
    ]
    last_err = ""
    for url in urls:
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                data = resp.read()
            if data[:4] == b"%PDF":
                out_path.write_bytes(data)
                return True, f"downloaded ({len(data):,} bytes)"
            last_err = f"Non-PDF response ({len(data)} bytes)"
        except Exception as e:
            last_err = f"{type(e).__name__}: {e}"
    return False, last_err


def _color_ratio(page: pymupdf.Page) -> float:
    pix = page.get_pixmap(matrix=pymupdf.Matrix(0.2, 0.2), alpha=False)
    s = pix.samples
    n = len(s)
    cpx = 0
    tpx = 0
    for i in range(0, n - 2, 30):
        r_, g_, b_ = s[i], s[i + 1], s[i + 2]
        if max(r_, g_, b_) - min(r_, g_, b_) > 25:
            cpx += 1
        tpx += 1
    return cpx / max(1, tpx)


def find_real_start_page(doc: pymupdf.Document) -> int:
    """Detect the 0-based index of the first real book page after Free Gurukul boilerplate."""
    limit = min(8, len(doc))
    # First look for the Vivekananda quote page (usually index 3 or 4, color ratio ~0.281)
    # or Free Gurukul boilerplate markers.
    last_boilerplate = -1
    for idx in range(limit):
        txt = doc[idx].get_text("text").lower()
        cr = _color_ratio(doc[idx])
        if idx == 0 and ("freegurukul" in txt or cr > 0.55):
            last_boilerplate = 0
            continue
        if idx == 1 and abs(cr - 0.701) < 0.03:
            last_boilerplate = 1
            continue
        if "freegurukul" in txt or "9042020123" in txt:
            last_boilerplate = idx
            continue
        # Known Free Gurukul boilerplate pages: p3 yellow border (~0.225), p4 DLI/Mohan (~0.348 / ~0.155 / ~0.327), p5 Vivekananda (~0.281)
        if idx in (2, 3, 4) and (
            abs(cr - 0.225) < 0.02
            or abs(cr - 0.281) < 0.02
            or (idx == 3 and (abs(cr - 0.348) < 0.025 or abs(cr - 0.327) < 0.025 or abs(cr - 0.155) < 0.015))
        ):
            last_boilerplate = idx
            continue
        # Stop scanning once we've hit a real non-boilerplate page after boilerplate
        if last_boilerplate >= 0:
            break
    return min(last_boilerplate + 1, max(0, len(doc) - 1))


def inspect_pdf(book: dict[str, Any], pdf_path: Path, dl_msg: str, out_dir: Path) -> dict[str, Any]:
    no = book["catalog_no"]
    try:
        doc = pymupdf.open(pdf_path)
        n_pages = len(doc)
        start_idx = find_real_start_page(doc)

        # Collect embedded text from first 8 real pages (skipping blank pages)
        text_snippets: list[dict[str, Any]] = []
        render_indices: list[int] = []
        for idx in range(start_idx, min(n_pages, start_idx + 10)):
            txt = re.sub(r"\s+", " ", doc[idx].get_text("text")).strip()
            if txt:
                text_snippets.append({"page": idx + 1, "text": txt[:600]})
            # Check if page is nearly blank before picking it for visual inspection
            pix_chk = doc[idx].get_pixmap(matrix=pymupdf.Matrix(0.15, 0.15), alpha=False)
            non_white = sum(1 for i in range(0, len(pix_chk.samples) - 2, 15)
                            if pix_chk.samples[i] < 235 or pix_chk.samples[i+1] < 235 or pix_chk.samples[i+2] < 235)
            total_chk = max(1, (len(pix_chk.samples) - 2) // 15)
            if len(render_indices) < 4 and (non_white / total_chk) > 0.008:
                render_indices.append(idx)

        if not render_indices and start_idx < n_pages:
            render_indices = [start_idx]

        # Render 1 horizontal strip PNG per book (up to 4 real pages side-by-side)
        strip_path = out_dir / f"book_{no:04d}.png"
        cell_w, cell_h = 340, 470
        strip_doc = pymupdf.open()
        spage = strip_doc.new_page(width=len(render_indices) * cell_w, height=cell_h + 30)
        spage.draw_rect(spage.rect, fill=(0.96, 0.95, 0.93))
        header = f"#{no} | {book['english_title']} | {book['pages']}p | {book['size_mb']}MB | real_start=p{start_idx+1}"
        spage.insert_text((10, 20), header[:120], fontsize=12, color=(0.1, 0.1, 0.1))
        for ci, pidx in enumerate(render_indices):
            pix = doc[pidx].get_pixmap(dpi=120, alpha=False)
            rect = pymupdf.Rect(ci * cell_w + 6, 28, (ci + 1) * cell_w - 6, cell_h + 24)
            spage.draw_rect(rect, color=(0.75, 0.75, 0.75), fill=(1, 1, 1))
            spage.insert_image(rect, stream=pix.tobytes("png"), keep_proportion=True)
            spage.insert_text((ci * cell_w + 10, 42), f"p.{pidx+1}", fontsize=10, color=(0.7, 0.1, 0.1))
        strip_doc[0].get_pixmap(dpi=120).save(str(strip_path))
        strip_doc.close()
        doc.close()

        return {
            "catalog_no": no,
            "ok": True,
            "dl": dl_msg,
            "pdf_pages": n_pages,
            "real_start_page": start_idx + 1,
            "rendered_pages": [i + 1 for i in render_indices],
            "strip_png": str(strip_path),
            "has_text_layer": len(text_snippets) > 0,
            "text_snippets": text_snippets[:4],
        }
    except Exception as e:
        return {"catalog_no": no, "ok": False, "error": f"{type(e).__name__}: {e}"}


def build_batch_sheets(meta_list: list[dict[str, Any]], out_dir: Path, per_sheet: int = 4) -> list[str]:
    """Stack book strips into 4-book vertical inspection sheets for fast multimodal reading."""
    sheets: list[str] = []
    ok_items = [m for m in meta_list if m.get("ok") and Path(m["strip_png"]).exists()]
    for si in range(0, len(ok_items), per_sheet):
        chunk = ok_items[si : si + per_sheet]
        imgs = [pymupdf.open(m["strip_png"]) for m in chunk]
        max_w = max(im[0].rect.width for im in imgs)
        total_h = sum(im[0].rect.height + 8 for im in imgs)
        doc = pymupdf.open()
        page = doc.new_page(width=max_w, height=total_h)
        page.draw_rect(page.rect, fill=(0.88, 0.86, 0.84))
        y = 0
        for im, m in zip(imgs, chunk):
            r = im[0].rect
            page.insert_image(pymupdf.Rect(0, y, r.width, y + r.height), filename=m["strip_png"])
            y += r.height + 8
            im.close()
        spath = out_dir / f"sheet_{si // per_sheet + 1:02d}.png"
        doc[0].get_pixmap(dpi=100).save(str(spath))
        doc.close()
        sheets.append(str(spath))
    return sheets


def main() -> None:
    parser = argparse.ArgumentParser(description="Download PDFs and extract front-matter sheets for grounded metadata.")
    parser.add_argument("--category", type=str, required=True, help='English category name, e.g. "Bhagavad Gita"')
    parser.add_argument("--workers", type=int, default=6, help="Concurrent download/render workers (default: 6)")
    args = parser.parse_args()

    books = json.loads(CATALOG_JSON.read_text(encoding="utf-8"))
    targets = [b for b in books if b["category_en"].lower() == args.category.lower()]
    if not targets:
        raise SystemExit(f"No books matched category {args.category!r}")

    PDF_DIR.mkdir(exist_ok=True)
    out_dir = FM_DIR / slugify(args.category)
    out_dir.mkdir(parents=True, exist_ok=True)

    print(f"Processing {len(targets)} books in {args.category!r} (~{sum(b['size_mb'] for b in targets)} MB)...")
    t0 = time.monotonic()

    # Step 1: Download all PDFs in parallel (thread-safe urllib only)
    dl_status: dict[int, tuple[bool, Path, str]] = {}
    def _dl(b: dict[str, Any]) -> tuple[int, bool, Path, str]:
        p = PDF_DIR / f"{b['catalog_no']:04d}_{b['drive_id']}.pdf"
        ok, msg = download_pdf(b, p)
        return (b["catalog_no"], ok, p, msg)

    done = 0
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futs = [pool.submit(_dl, b) for b in targets]
        for fut in as_completed(futs):
            no, ok, p, msg = fut.result()
            dl_status[no] = (ok, p, msg)
            done += 1
            if done % 15 == 0 or done == len(targets):
                print(f"  downloaded {done}/{len(targets)} ({time.monotonic() - t0:.1f}s)")

    # Step 2: Inspect & render front matter sequentially (PyMuPDF is not thread-safe)
    results: list[dict[str, Any]] = []
    for idx, b in enumerate(targets, 1):
        ok, p, msg = dl_status[b["catalog_no"]]
        if not ok:
            results.append({"catalog_no": b["catalog_no"], "ok": False, "error": msg})
        else:
            results.append(inspect_pdf(b, p, msg, out_dir))
        if idx % 15 == 0 or idx == len(targets):
            ok_so_far = sum(1 for r in results if r["ok"])
            print(f"  rendered {idx}/{len(targets)} ({ok_so_far} ok, {time.monotonic() - t0:.1f}s)")

    results.sort(key=lambda r: r["catalog_no"])
    sheets = build_batch_sheets(results, out_dir, per_sheet=4)

    summary = {
        "category": args.category,
        "total": len(targets),
        "ok": sum(1 for r in results if r["ok"]),
        "failed": [r for r in results if not r["ok"]],
        "with_text_layer": sum(1 for r in results if r.get("has_text_layer")),
        "sheets": sheets,
        "books": results,
    }
    meta_path = out_dir / "frontmatter_meta.json"
    meta_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"\nFinished in {time.monotonic() - t0:.1f}s:")
    print(f"  OK:              {summary['ok']}/{summary['total']}")
    print(f"  With text layer: {summary['with_text_layer']}")
    print(f"  Batch sheets:    {len(sheets)}")
    if summary["failed"]:
        print("  Failed:", summary["failed"])


if __name__ == "__main__":
    main()
