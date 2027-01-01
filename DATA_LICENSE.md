# Data & Metadata License (CC BY 4.0)

The curated, human-directed, AI-assisted bilingual book descriptions, verified
author/publication annotations, and search-index metadata compiled for this project
(including `book_descriptions.json` and `external_books.json`) are released under
the **Creative Commons Attribution 4.0 International License (CC BY 4.0)**, with
per-row AI origin, source grounding, and human-review status transparently recorded
in each entry's `provenance` field.

- **Attribution:** Sunil Vemuri & Prof. Rao Vemuri — *Free Telugu Books Catalog*
  (`https://sunil-vemuri.github.io/telugu-books-catalog/`)
- **Full license text:** https://creativecommons.org/licenses/by/4.0/

## Boundaries & Third-Party Rights

To clearly respect every contributor's work, this project separates four distinct layers:

1. **Web Interface & Build Scripts (MIT License):**
   The site design, search/filter UI, PDF parsing scripts, and tooling created by
   **Sunil Vemuri & Prof. Rao Vemuri** are licensed under the MIT License (see `LICENSE`).
2. **Curated Bilingual Descriptions & Metadata (CC BY 4.0):**
   Human-directed, AI-assisted English and Telugu book summaries and grounded
   bibliographic metadata compiled by **Sunil Vemuri & Prof. Rao Vemuri** (each
   tagged with its AI origin, grounding level, and human-review status) may be
   shared and adapted with attribution under CC BY 4.0.
3. **Source Book Catalog & Links (Free Gurukul Education Foundation):**
   The underlying catalog (*3500 Free Telugu Books, V5.0* — 3,438 verified readable
   books after excluding 8 deleted Drive links) and all linked Google Drive PDFs are
   compiled and freely shared by **Free Gurukul Education Foundation**
   (https://www.freegurukul.org, NGO Regd. No: 315/2018).
   This site is an independent searchable web index and hosts **no PDF files**.
4. **Original Books & Book Covers (Respective Rights Holders):**
   All copyrights in the linked books, texts, translations, and low-resolution cover
   thumbnails remain strictly with their respective authors, translators, publishers,
   or the public domain. Nothing in this repository claims ownership over or grants
   redistribution rights to any underlying book.

## Machine-Readable Rights Status (`rights_status`)

Every entry in `book_descriptions.json` carries a `rights_status` field, intended to let
both human readers and automated tools (e.g. AI training-data pipelines) tell at a glance
what can safely be reused from this catalog, distinct from the curated metadata's own
CC BY 4.0 license described above. Values:

- **`confirmed-open`** — The underlying book itself (not just our description of it) is
  independently verified as public domain, or carries an explicit open license (e.g. CC
  BY-SA) from its original source. Safe to treat as usable, subject to that work's own
  license terms.
- **`ai-training-permitted`** — The rightsholder has explicitly granted permission for
  this specific work to be included in an AI-training dataset, but has **not** granted a
  general open license — don't treat this the same as `confirmed-open`, and don't imply
  any right to redistribute, republish, or otherwise reuse the work outside AI-training
  contexts. Each grant is individually tracked in `RIGHTSHOLDER_PERMISSIONS_LEDGER.md`
  (who granted it, for which works, and when), with the underlying correspondence kept
  privately rather than in this repo.
- **`confirmed-open-noncommercial`** — The underlying book is independently verified as
  openly viewable/linkable under an explicit license, but that license carries a
  non-commercial restriction (e.g. CC BY-NC from the rightsholder). Safe to catalog, link
  to, and describe; **not** equivalent to `confirmed-open` for AI-training or other
  commercial use — respect the NC term.
- **`link-only-unknown`** — The default for most books in this catalog today. We link to
  the original source, but make **no claim** about that specific book's copyright status
  — it may be public domain, author-permitted, or still under copyright. Treat as **not
  cleared** for reuse or AI training until individually verified.
- **`link-only-presumed-in-copyright`** — Computed from the author's death year or a
  clearly modern/recent publication date; not an explicit confirmation, but a reasoned
  default against openness.
- **`link-only-in-copyright`** — The source itself explicitly confirms the work is still
  under copyright.
- **`restricted`** — The source explicitly prohibits reuse, scraping, or AI/ML ingestion
  beyond personal reading (e.g. some third-party devotional-text archives we evaluated but
  did not include). Reserved for any such source added for discoverability purposes only.

This field is deliberately conservative: a book is only ever marked `confirmed-open` after
specific, individual verification, never by default or by association with an otherwise
reputable source.

## Corrections & Removal Requests

If you are a rights holder requesting removal of a link or cover thumbnail, or a
reader reporting a metadata correction, please open an issue at:
https://github.com/sunil-vemuri/telugu-books-catalog/issues
