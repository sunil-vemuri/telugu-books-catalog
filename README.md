# Free Telugu Books Catalog — ఉచిత తెలుగు పుస్తకాల జాబితా

A fast, self-contained, bilingual (**English / తెలుగు**) web catalog of **22,094 free Telugu
books, essays, poems, newspapers, and audio pieces** across **55 categories** (organized
into 11 thematic shelves), aggregated from **21 sources** — Free Gurukul Education
Foundation, eemaata.com, the Internet Archive (Digital Library of India, Bharati literary
monthly, and Pre-1924 classics), maganti.org, koumudi.net, the Vanguri Foundation, Telugu
Wikisource, StoryWeaver (Pratham Books), Project Gutenberg, Library of Congress, Vihanga,
Saaranga, the British Library's Endangered Archives Programme (EAP038), Bloom Library,
andhrabharati.com, telugubhagavatam.org, and teluguramayanah.com — built for GitHub Pages with instant in-browser reading where possible and a clean
external link everywhere else.

**Live site:** https://sunil-vemuri.github.io/telugu-books-catalog/

## Features

- **Bilingual UI toggle** (`English` / `తెలుగు`) rendered with `Noto Sans Telugu`, plus an in-page **Text Size toggle** (`A` / `A+` / `A++`) and OS text-scale / WCAG AA+ accessibility support, light and dark mode (follows `prefers-color-scheme`)
- **Instant search** across Telugu titles, spaced English titles, grounded authors (clickable to filter by author), publishers, descriptions, years, categories, source, and catalog numbers
- **11 illustrated library shelves** (Stories/Novels/Humor, Children & Young Readers, Society/History/Learning, Essays/Criticism/Interviews, Poetry/Drama/Classics, Epics & Scriptures, Saints/Deities/Biographies, Vedas & Classical Knowledge, Yoga & Spiritual Paths, Music & Devotional Songs, Radio/Recordings/Performances) across 55 sub-categories, plus a cross-cutting **Era filter** and reader-focused sorting (`Featured`, `Title A–Z / అ–హ`, `Author A–Z / అ–హ`, `Year Newest / Oldest`)
- **Grounded bibliographic metadata & bilingual descriptions** for every entry, with per-row AI-origin/confidence (`provenance`) and a rights-status field tracked separately from the reader-facing UI — see `DATA_LICENSE.md`
- **Hybrid book covers:** 10,144 real covers (local thumbnails and remote-hosted where a source permits hotlinking) alongside themed shelf miniatures for everything else, with lazy loading
- **In-browser PDF preview modal** for Google Drive-hosted books, with a clean external-link fallback (Open in Drive / visit source ↗) for everything hosted elsewhere
- **Spotlight** (curated/rotating picks) and an **Ask AI** shortcut (ChatGPT) per book, alongside source attribution
- **Browser Back/Forward history navigation**, clickable Home brand link, direct-share URLs (`?book=322`, `?cat=epics`, `?cat=ramayana&lang=te`, `?q=...`), and one-click **Copy Link**
- **Saved Reading List** persisted locally in `localStorage`

## Hugging Face dataset

The project's own bilingual metadata (titles, authors, years, categories, descriptions — not
the underlying books) is packaged as a CC BY 4.0 dataset for Telugu NLP/AI work. See
`huggingface_dataset/README.md` for the full schema, source breakdown, and current stats; see
`SOURCE_DECISIONS.md` for the per-source site-inclusion and AI-training legal/permissions
status of the underlying works themselves (a separate question from the metadata's own
license).

## Project Structure

- `build_html.py` — Generates the single, self-contained `index.html` from `telugu_books_catalog.json` plus `external_books.json`.
- `telugu_books_catalog.json` — The original Free Gurukul-sourced catalog (3,446 entries; 8 confirmed dead Drive links excluded at build time).
- `external_books.json` — All externally-hosted sources (books + descriptions), each carrying a `rights_status` and `provenance` field per entry — see `DATA_LICENSE.md`.
- `real_covers.json` & `covers/` — 10,144 real cover entries (local thumbnails and permitted remote hotlinks).
- `collections/` — bespoke vintage Indian bookplate illustrations for the top-level shelves.
- `og-card.png` — 1200×630 bilingual Open Graph social preview card for link sharing.
- `huggingface_dataset/` — The regenerable CC BY 4.0 metadata export (JSONL/CSV) and its own README/dataset card.
- `SOURCE_DECISIONS.md` — Source-level rollup of site-inclusion and AI-training legal/permission status, including evaluated-but-not-included candidates.
- `RIGHTSHOLDER_PERMISSIONS_LEDGER.md` — Per-rightsholder permission-grant tracking and outreach templates.
- `index.html` — Ready-to-host static site for GitHub Pages.
- `LICENSE` & `DATA_LICENSE.md` — Dual licensing details (MIT for code, CC BY 4.0 for curated descriptions/metadata).
- `parse_catalog.py` — Legacy: parses the original `3500-FreeTeluguBooks.pdf` source PDF into `telugu_books_catalog.json`. Only needed if re-deriving the Free Gurukul base catalog from scratch.
- `check_links.py` — Checks Google Drive link health across a stratified sample (`--sample N`) or the full catalog (`--all`).

## Rebuilding Locally

```bash
python3 -m venv .venv
.venv/bin/pip install pymupdf pandas

# Rebuild index.html from telugu_books_catalog.json + external_books.json
.venv/bin/python build_html.py --external external_books.json --featured featured.json

# Optional: sample Google Drive link health check
.venv/bin/python check_links.py --sample 30

# Optional: regenerate the Hugging Face dataset export
.venv/bin/python huggingface_dataset/build_dataset.py
```

## Credits, Attribution & Licensing

- **Web Catalog & Curation:** Created and curated by **Sunil Vemuri & Prof. Rao Vemuri**.
  - **Code & build scripts:** [MIT License](LICENSE)
  - **Curated bilingual descriptions & metadata** (`book_descriptions.json`): [CC BY 4.0](DATA_LICENSE.md)
- **Source Catalogs:** This project is an independent, searchable web index aggregating content from 21 sources, starting with the *3500 Free Telugu Books (V5.0)* catalog compiled and freely shared by **Free Gurukul Education Foundation** ([www.freegurukul.org](https://www.freegurukul.org), NGO Regd. No: 315/2018), and now also including eemaata.com, the Internet Archive, maganti.org, koumudi.net, the Vanguri Foundation, Telugu Wikisource, StoryWeaver/Pratham Books, Project Gutenberg, the Library of Congress, Vihanga, Saaranga, the British Library's Endangered Archives Programme, Bloom Library, andhrabharati.com, telugubhagavatam.org, teluguramayanah.com, kathanilayam.com, sanchika.com, and ebooks.tirumala.org (Tirumala Tirupati Devasthanams ePublications).
- **Underlying Books & Covers:** **No PDF files or full text are hosted in this repository or on the website.** Free Gurukul's books open directly on Google Drive; everything else links out to its own original source. Copyrights to the underlying books and cover artwork remain strictly with their respective authors, translators, publishers, or the public domain — see `DATA_LICENSE.md` for the per-source/per-item `rights_status` this project tracks.

## Corrections & Copyright Notices

To report a metadata correction, broken link, or copyright removal request for any link or cover thumbnail, please open an issue on [GitHub Issues](https://github.com/sunil-vemuri/telugu-books-catalog/issues).
