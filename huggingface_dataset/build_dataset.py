#!/usr/bin/env python3
"""Build the Hugging Face dataset export from the live catalog sources.

Reads telugu_books_catalog.json + book_descriptions.json (the Free Gurukul
base catalog) and external_books.json (eemaata/DLI/maganti.org/koumudi.net/
Vanguri Foundation/Wikisource/Gutenberg), joins books to their descriptions
by catalog_no, and writes a single flat dataset matching the schema
documented in README.md.

Usage: python3 build_dataset.py
Outputs: telugu_books_catalog_dataset.jsonl, telugu_books_catalog_dataset.csv
(both written into this directory)
"""
import csv
import json
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent
OUT_DIR = Path(__file__).resolve().parent

PROVENANCE_DEFAULT = {
    "origin": "ai_generated",
    "model": "unknown",
    "grounding": "unknown",
    "human_reviewed": "none",
    "reviewer": None,
    "review_date": None,
}


def load_json(name):
    with (PROJECT_DIR / name).open("r", encoding="utf-8") as f:
        return json.load(f)


def base_rows():
    catalog = load_json("telugu_books_catalog.json")
    books = catalog["books"] if isinstance(catalog, dict) else catalog
    descs = load_json("book_descriptions.json")
    rows = []
    for b in books:
        cno = b["catalog_no"]
        d = descs.get(str(cno), {})
        rows.append({
            "catalog_no": cno,
            "telugu_title": b.get("telugu_title"),
            "english_title": b.get("english_title"),
            "author_te": d.get("author_te"),
            "author_en": d.get("author_en"),
            "year": d.get("year"),
            "desc_en": d.get("desc_en"),
            "desc_te": d.get("desc_te"),
            "category": b.get("category"),
            "category_en": b.get("category_en"),
            "content_format": b.get("content_format") or "book",
            "source_label": "Free Gurukul Education Foundation",
            "source_type": "external",
            "external_url": b.get("drive_url") or "",
            "rights_status": d.get("rights_status") or "link-only-unknown",
            "provenance": d.get("provenance") or dict(PROVENANCE_DEFAULT),
        })
    return rows


def external_rows():
    eb = load_json("external_books.json")
    books = eb["books"]
    descs = eb["descriptions"]
    rows = []
    for b in books:
        cno = b["catalog_no"]
        d = descs.get(str(cno), {})
        rows.append({
            "catalog_no": cno,
            "telugu_title": b.get("telugu_title"),
            "english_title": b.get("english_title"),
            "author_te": d.get("author_te"),
            "author_en": d.get("author_en"),
            "year": d.get("year"),
            "desc_en": d.get("desc_en"),
            "desc_te": d.get("desc_te"),
            "category": b.get("category"),
            "category_en": b.get("category_en"),
            "content_format": b.get("content_format") or "book",
            "source_label": b.get("source_label"),
            "source_type": b.get("source_type") or "external",
            "external_url": b.get("external_url") or "",
            "rights_status": d.get("rights_status") or "link-only-unknown",
            "provenance": d.get("provenance") or dict(PROVENANCE_DEFAULT),
        })
    return rows


def main():
    rows = base_rows() + external_rows()
    rows.sort(key=lambda r: r["catalog_no"])

    seen = set()
    for r in rows:
        if r["catalog_no"] in seen:
            raise SystemExit(f"duplicate catalog_no {r['catalog_no']} -- aborting, fix source data first")
        seen.add(r["catalog_no"])

    jsonl_path = OUT_DIR / "telugu_books_catalog_dataset.jsonl"
    with jsonl_path.open("w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    csv_path = OUT_DIR / "telugu_books_catalog_dataset.csv"
    flat_fields = [
        "catalog_no", "telugu_title", "english_title", "author_te", "author_en",
        "year", "desc_en", "desc_te", "category", "category_en", "content_format",
        "source_label", "source_type", "external_url", "rights_status",
        "provenance_origin", "provenance_model", "provenance_grounding",
        "provenance_human_reviewed", "provenance_reviewer", "provenance_review_date",
    ]
    with csv_path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=flat_fields)
        w.writeheader()
        for r in rows:
            p = r["provenance"] or {}
            flat = {k: v for k, v in r.items() if k != "provenance"}
            flat.update({
                "provenance_origin": p.get("origin"),
                "provenance_model": p.get("model"),
                "provenance_grounding": p.get("grounding"),
                "provenance_human_reviewed": p.get("human_reviewed"),
                "provenance_reviewer": p.get("reviewer"),
                "provenance_review_date": p.get("review_date"),
            })
            w.writerow(flat)

    with_desc = sum(1 for r in rows if r["desc_en"])
    print(f"Wrote {len(rows)} rows ({with_desc} with desc_en, {len(rows) - with_desc} without) to:")
    print(f"  {jsonl_path}")
    print(f"  {csv_path}")


if __name__ == "__main__":
    main()
