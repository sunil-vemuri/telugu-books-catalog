# Free Telugu Books Catalog — ఉచిత తెలుగు పుస్తకాల జాబితా

A fast, self-contained, bilingual (**English / తెలుగు**) web catalog of **3,446 free Telugu books** across **34 categories**, built for GitHub Pages with instant in-browser reading via Google Drive.

**Live site:** https://sunil-vemuri.github.io/telugu-books-catalog/

## Features

- **Bilingual UI toggle** (`English` / `తెలుగు`) rendered with `Noto Sans Telugu`
- **Instant search** across Telugu titles, English titles (including space-separated CamelCase matching), categories, and catalog numbers
- **Category filtering & sorting** by catalog `#`, page count, or file size (MB)
- **In-browser PDF preview modal** (`drive.google.com/file/d/<FILE_ID>/preview`) plus direct Google Drive links
- **Direct-share URLs** (`?book=322`, `?cat=ramayana&lang=te`, `?q=...`) and one-click **Copy Link**
- **Saved Reading List** persisted locally in `localStorage`

## Project Structure

- `parse_catalog.py` — Parses `3500-FreeTeluguBooks.pdf` using PyMuPDF (repairing the PDF's embedded Mallanna Telugu font `ToUnicode` CMaps via OpenType `cmap`/`GSUB` tables) and exports `telugu_books_catalog.json` and `telugu_books_catalog.csv` (`utf-8-sig`).
- `build_html.py` — Generates the single, self-contained `index.html` from `telugu_books_catalog.json`.
- `check_links.py` — Checks Google Drive link health across a stratified sample (`--sample N`) or the full catalog (`--all`).
- `telugu_books_catalog.json` — Deduplicated catalog data for all 3,446 books.
- `index.html` — Ready-to-host static site for GitHub Pages.

## Rebuilding Locally

```bash
python3 -m venv .venv
.venv/bin/pip install pymupdf pandas

# Re-parse source PDF (not committed to git)
.venv/bin/python parse_catalog.py

# Rebuild index.html
.venv/bin/python build_html.py

# Optional: sample Google Drive link health check
.venv/bin/python check_links.py --sample 30
```

## Source Attribution & Disclaimer

This project is an independent, searchable web index of the *3500 Free Telugu Books (V5.0)* catalog compiled and freely shared by **Free Gurukul Education Foundation** ([www.freegurukul.org](https://www.freegurukul.org), NGO Regd. No: 315/2018).

**No PDF files are hosted in this repository or on the website.** All links open files directly on Google Drive; book copyrights remain with their respective authors, publishers, or the public domain.
