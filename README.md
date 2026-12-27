# Free Telugu Books Catalog — ఉచిత తెలుగు పుస్తకాల జాబితా

A fast, self-contained, bilingual (**English / తెలుగు**) web catalog of **3,438 verified free Telugu books** across **34 categories** (organized into 6 thematic clusters), built for GitHub Pages with instant in-browser reading via Google Drive.

**Live site:** https://sunil-vemuri.github.io/telugu-books-catalog/

## Features

- **Bilingual UI toggle** (`English` / `తెలుగు`) rendered with `Noto Sans Telugu`, plus an in-page **Text Size toggle** (`A` / `A+` / `A++`) and OS text-scale / WCAG AA+ accessibility support
- **Instant search** across Telugu titles, spaced English titles, grounded authors (clickable to filter by author), publishers, descriptions, years, categories, and catalog numbers
- **6 illustrated library collections with color-coded sub-category icons & 1-sentence bilingual guides**, grouped alphabetical dropdown, and reader-focused sorting (`Featured`, `Title A–Z / అ–హ`, `Author A–Z / అ–హ`, `Year Newest / Oldest`)
- **Grounded bibliographic metadata & bilingual descriptions** for all 3,438 books across all 34 categories (verified directly from PDF front matter), with expandable card blurbs and publisher details in the reader modal
- **Hybrid book covers:** 153 visually-verified illustrated book covers alongside 34 category-themed 5:7 hardcover miniatures
- **In-browser PDF preview modal** (`drive.google.com/file/d/<FILE_ID>/preview`) with an **Open in Drive ↗** option inside the reader
- **Browser Back/Forward history navigation**, clickable Home brand link, direct-share URLs (`?book=322`, `?cat=epics`, `?cat=ramayana&lang=te`, `?q=...`), and one-click **Copy Link**
- **Saved Reading List** persisted locally in `localStorage`

## Project Structure

- `parse_catalog.py` — Parses `3500-FreeTeluguBooks.pdf` using PyMuPDF (repairing the PDF's embedded Mallanna Telugu font `ToUnicode` CMaps via OpenType `cmap`/`GSUB` tables) and exports `telugu_books_catalog.json` and `telugu_books_catalog.csv` (`utf-8-sig`).
- `build_html.py` — Generates the single, self-contained `index.html` from `telugu_books_catalog.json`.
- `check_links.py` — Checks Google Drive link health across a stratified sample (`--sample N`) or the full catalog (`--all`).
- `telugu_books_catalog.json` — Deduplicated catalog data parsed from the source PDF (3,446 entries; 8 confirmed 404 Drive links are excluded at HTML build time, leaving 3,438 verified readable books).
- `book_descriptions.json` — Grounded authors, publication years, and bilingual descriptions verified directly from PDF front matter (`CC BY 4.0`), plus a per-book `rights_status` field (see `DATA_LICENSE.md`) flagging whether the underlying book itself is confirmed-open, unverified, or restricted — separate from the curated metadata's own license.
- `collections/` — 6 bespoke vintage Indian bookplate illustrations for the top-level library collections.
- `real_covers.json` & `covers/` — 153 visually-verified real illustrated book cover thumbnails.
- `og-card.png` — 1200×630 bilingual Open Graph social preview card for link sharing.
- `index.html` — Ready-to-host static site for GitHub Pages.
- `LICENSE` & `DATA_LICENSE.md` — Dual licensing details (MIT for code, CC BY 4.0 for curated descriptions/metadata).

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

## Credits, Attribution & Licensing

- **Web Catalog & Curation:** Created and curated by **Sunil Vemuri & Prof. Rao Vemuri**.
  - **Code & build scripts:** [MIT License](LICENSE)
  - **Curated bilingual descriptions & metadata** (`book_descriptions.json`): [CC BY 4.0](DATA_LICENSE.md)
- **Source Catalog & PDFs:** This project is an independent, searchable web index of the *3500 Free Telugu Books (V5.0)* catalog compiled and freely shared by **Free Gurukul Education Foundation** ([www.freegurukul.org](https://www.freegurukul.org), NGO Regd. No: 315/2018).
- **Underlying Books & Covers:** **No PDF files are hosted in this repository or on the website.** All links open files directly on Google Drive; copyrights to the underlying books and cover artwork remain strictly with their respective authors, translators, publishers, or the public domain.

## Corrections & Copyright Notices

To report a metadata correction, broken link, or copyright removal request for any link or cover thumbnail, please open an issue on [GitHub Issues](https://github.com/sunil-vemuri/telugu-books-catalog/issues).
