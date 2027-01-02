#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generate a self-contained bilingual index.html for GitHub Pages from telugu_books_catalog.json."""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent
JSON_IN = PROJECT_DIR / "telugu_books_catalog.json"
DESC_IN = PROJECT_DIR / "book_descriptions.json"
COVERS_IN = PROJECT_DIR / "real_covers.json"
HTML_OUT = PROJECT_DIR / "index.html"

# Confirmed HTTP 404 (deleted/missing) on Free Gurukul's Google Drive during full archival verification
DEAD_DRIVE_NOS = {1131, 1330, 1331, 1332, 1333, 1334, 1335, 1380}


def build_compact_payload(
    books: list[dict], descriptions: dict[str, dict], covers: dict[str, str]
) -> dict:
    """Pack books into a compact JSON payload to keep index.html fast and lightweight."""
    cat_counts = Counter((b["category"], b["category_en"]) for b in books)
    # Sort categories by book count descending
    categories = [
        {"te": te, "en": en, "count": cnt}
        for (te, en), cnt in cat_counts.most_common()
    ]
    cat_to_idx = {c["te"]: i for i, c in enumerate(categories)}

    # Compact tuple per book:
    # [catalog_no, cat_idx, telugu_title, english_title, pages, size_mb, drive_id,
    #  source_type, external_url, source_label, content_format, media_url, date_added,
    #  sources]
    # source_type defaults to "drive" (Google Drive-hosted PDF, the original model);
    # "external" means externalUrl is a direct link with no in-browser preview
    # (e.g. a Telugu Wikisource page) — see external_books.json.
    # content_format defaults to "" (treated as "book"); "essay"/"audio"/"photo" get
    # format-aware card/modal treatment. media_url, when set, is a direct link to the
    # underlying audio/image file (distinct from external_url, which stays the source
    # page) used to mount an inline <audio>/<img> preview instead of the usual iframe.
    # date_added (ISO "YYYY-MM-DD", batch-level granularity) is when *we* added this
    # item to the catalog — distinct from descriptions[].year, which is when the work
    # itself was originally published. The former drives a "recently added" view; the
    # latter would drive "recently published," which for this catalog rarely applies
    # since almost everything here is a digitization of older public-domain work.
    # sources: optional list of additional {url, label} read/view/listen links for the
    # same underlying work hosted elsewhere (e.g. the same book scanned by DLI *and*
    # mirrored on a foundation's own site). The primary source stays in external_url/
    # source_label/driveId as before; this list is purely additive extras, compacted
    # to [[url, label], ...] so entries without alternates cost nothing extra.
    rows = [
        [
            b["catalog_no"],
            cat_to_idx[b["category"]],
            b["telugu_title"],
            b["english_title"],
            b["pages"],
            b["size_mb"],
            b["drive_id"],
            b.get("source_type", "drive"),
            b.get("external_url", ""),
            b.get("source_label", ""),
            b.get("content_format", ""),
            b.get("media_url", ""),
            b.get("date_added", ""),
            [[s.get("url", ""), s.get("label", "")] for s in b.get("sources", [])],
        ]
        for b in books
    ]
    # Compact map of grounded descriptions keyed by catalog_no:
    # [author_en, author_te, year, desc_en, desc_te, publisher_en, rights_status,
    #  provenance_origin, human_reviewed]
    # The last three drive the rights/provenance badges -- empty strings for
    # Free Gurukul's own native catalog, which carries neither field.
    desc_compact = {}
    for no_str, d in descriptions.items():
        provenance = d.get("provenance") or {}
        desc_compact[str(no_str)] = [
            d.get("author_en") or "",
            d.get("author_te") or "",
            str(d.get("year")) if d.get("year") is not None else "",
            d.get("desc_en") or "",
            d.get("desc_te") or "",
            d.get("publisher_en") or "",
            d.get("rights_status") or "",
            provenance.get("origin") or "",
            provenance.get("human_reviewed") or "",
        ]
    return {
        "total": len(books),
        "categories": categories,
        "books": rows,
        "descriptions": desc_compact,
        "covers": covers,
    }


def safe_inline_json(obj: object) -> str:
    """Serialize JSON safely for embedding inside a <script> tag."""
    raw = json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
    return raw.replace("</", "<\\/").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")


HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <meta name="text-scale" content="scale">
  <title>Telugu Literary Commons — తెలుగు సాహిత్య సంపద</title>
  <meta name="description" content="తెలుగు సాహిత్య సంపద · Telugu Literary Commons — a free, bilingual discovery index for Telugu culture: thousands of books, essays, devotional & folk music, and photo archives, readable, listenable, and viewable instantly in your browser.">
  <meta name="theme-color" content="#B84A39">
  <link rel="icon" type="image/svg+xml" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E%3Cdefs%3E%3ClinearGradient id='g' x1='0' y1='0' x2='1' y2='1'%3E%3Cstop offset='0' stop-color='%23b8431b'/%3E%3Cstop offset='1' stop-color='%237e260b'/%3E%3C/linearGradient%3E%3C/defs%3E%3Crect width='64' height='64' rx='14' fill='url(%23g)'/%3E%3Ctext x='32' y='44' text-anchor='middle' font-family='serif' font-size='34' font-weight='700' fill='%23fff8ef'%3E%E0%B0%A4%E0%B1%86%3C/text%3E%3C/svg%3E">
  <meta property="og:type" content="website">
  <meta property="og:site_name" content="Telugu Literary Commons">
  <meta property="og:title" content="Telugu Literary Commons — తెలుగు సాహిత్య సంపద">
  <meta property="og:description" content="తెలుగు సాహిత్య సంపద · A free, bilingual discovery index linking out to thousands of Telugu books, essays, devotional & folk music, and photo archives across public archives — epics, scriptures, philosophy, poetry, biographies, and more. Read and listen directly in your browser.">
  <meta property="og:url" content="https://sunil-vemuri.github.io/telugu-books-catalog/">
  <meta property="og:image" content="https://sunil-vemuri.github.io/telugu-books-catalog/og-card.png">
  <meta property="og:image:width" content="1200">
  <meta property="og:image:height" content="630">
  <meta property="og:image:alt" content="Telugu Literary Commons — తెలుగు సాహిత్య సంపద — thousands of free Telugu books, essays, music & photo archives in English and Telugu">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="Telugu Literary Commons — తెలుగు సాహిత్య సంపద">
  <meta name="twitter:description" content="తెలుగు సాహిత్య సంపద · A free, bilingual Telugu literary discovery index — books, essays, music, and photo archives, readable and listenable instantly in your browser.">
  <meta name="twitter:image" content="https://sunil-vemuri.github.io/telugu-books-catalog/og-card.png">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Newsreader:wght@500;700&family=Noto+Sans+Telugu:wght@400;500;600;700&family=Noto+Serif+Telugu:wght@500;600;700&display=swap" rel="stylesheet">
  <script>
    // Applied before first paint to avoid a flash of the wrong theme: prefers a
    // stored choice, falls back to the OS preference on a first visit.
    (() => {
      try {
        const stored = localStorage.getItem('telugu_catalog_theme');
        const theme = stored === 'light' || stored === 'dark'
          ? stored
          : (window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light');
        document.documentElement.setAttribute('data-theme', theme);
      } catch (_) {
        document.documentElement.setAttribute('data-theme', 'dark');
      }
    })();
  </script>
  <style>
    /* Warm Parchment & Deep Forest (light) -- the default until a visitor's OS
       preference or a saved choice says otherwise; see the early <head> script
       that sets data-theme before first paint. */
    :root,
    [data-theme="light"] {
      color-scheme: light;
      --bg: #faf7f2;
      --bg-subtle: #f1ece1;
      --surface: #ffffff;
      --surface-hover: #fffcf7;
      --surface-warm: #fffdf9;
      --header-surface: #ffffff;
      --controls-bg: rgba(255, 255, 255, 0.94);
      --border: #e6dec9;
      --border-strong: #d4c8a8;
      --text: #1b2a26;
      --text-muted: #5e6b66;
      --text-soft: #44524d;
      --text-scale: 1;
      --accent: #1b3b33;
      --accent-hover: #2a4f44;
      --accent-soft: #e7eeec;
      --accent-border: #bfd3cc;
      --gold: #c7922e;
      --gold-soft: #fbf1df;
      --terracotta: #b84a39;
      --terracotta-soft: #fbeae7;
      --focus: #1b3b33;
      --monogram-bg: #1b3b33;
      --monogram-text: #e3b85b;
      --shadow-sm: 0 1px 2px rgba(27, 42, 38, 0.06);
      --shadow-md: 0 6px 20px rgba(27, 42, 38, 0.09);
      --shadow-lg: 0 24px 64px rgba(20, 30, 26, 0.28);
      --radius-sm: 8px;
      --radius-md: 12px;
      --radius-lg: 16px;
      --font-sans: 'Inter', 'Noto Sans Telugu', system-ui, -apple-system, sans-serif;
      --font-telugu: 'Noto Sans Telugu', 'Inter', system-ui, sans-serif;
      --font-display: 'Newsreader', 'Noto Serif Telugu', Georgia, serif;
      --rights-open-bg: #e7f4ea;
      --rights-open-border: #9fd1aa;
      --rights-open-text: #1a6b2f;
      --rights-linkonly-bg: #efece6;
      --rights-linkonly-border: transparent;
      --rights-linkonly-text: #525b57;
      --rights-restricted-bg: #fbeae7;
      --rights-restricted-border: #e7b8ad;
      --rights-restricted-text: #9a3b27;
      --prov-human-bg: #e8f0fe;
      --prov-human-border: transparent;
      --prov-human-text: #2255a4;
      --prov-sourceapi-bg: #efece6;
      --prov-sourceapi-border: transparent;
      --prov-sourceapi-text: #525b57;
      --prov-ai-bg: #fbf1df;
      --prov-ai-border: transparent;
      --prov-ai-text: #8a5e14;
    }

    /* Warm Archival Indigo (dark) */
    [data-theme="dark"] {
      color-scheme: dark;
      --bg: #12151e;
      --bg-subtle: #171b27;
      --surface: #1c2232;
      --surface-hover: #222940;
      --surface-warm: #1f2536;
      --header-surface: #161b28;
      --controls-bg: rgba(22, 27, 40, 0.92);
      --border: #2a3248;
      --border-strong: #3b4560;
      --text: #f5f2eb;
      --text-muted: #a5aebf;
      --text-soft: #bec5d2;
      --accent: #d4a146;
      --accent-hover: #e6b768;
      --accent-soft: #332a17;
      --accent-border: #5c4a24;
      --gold: #d4a146;
      --gold-soft: #332a17;
      --terracotta: #b84a39;
      --terracotta-soft: #3a2117;
      --focus: #d4a146;
      --monogram-bg: #b84a39;
      --monogram-text: #fff8f5;
      --shadow-sm: 0 1px 2px rgba(0, 0, 0, 0.4);
      --shadow-md: 0 6px 20px rgba(0, 0, 0, 0.5);
      --shadow-lg: 0 24px 64px rgba(0, 0, 0, 0.6);
      --rights-open-bg: rgba(46, 160, 67, 0.16);
      --rights-open-border: rgba(63, 185, 80, 0.45);
      --rights-open-text: #7ce38b;
      --rights-linkonly-bg: rgba(165, 174, 191, 0.14);
      --rights-linkonly-border: transparent;
      --rights-linkonly-text: #cbd2df;
      --rights-restricted-bg: rgba(184, 74, 57, 0.18);
      --rights-restricted-border: rgba(184, 74, 57, 0.4);
      --rights-restricted-text: #f3a08f;
      --prov-human-bg: rgba(88, 150, 255, 0.16);
      --prov-human-border: transparent;
      --prov-human-text: #9fc4ff;
      --prov-sourceapi-bg: rgba(165, 174, 191, 0.14);
      --prov-sourceapi-border: transparent;
      --prov-sourceapi-text: #cbd2df;
      --prov-ai-bg: rgba(212, 161, 70, 0.16);
      --prov-ai-border: transparent;
      --prov-ai-text: #ecc878;
    }

    *, *::before, *::after {
      box-sizing: border-box;
    }

    [hidden] {
      display: none !important;
    }

    html {
      scroll-behavior: smooth;
      -webkit-text-size-adjust: 100%;
      overflow-x: hidden;
    }

    body {
      margin: 0;
      background: var(--bg);
      color: var(--text);
      font-family: var(--font-sans);
      font-size: calc(1rem * var(--text-scale));
      line-height: 1.55;
      min-height: 100vh;
      display: flex;
      flex-direction: column;
      overflow-x: hidden;
    }

    body[data-text-scale="lg"] {
      --text-scale: 1.15;
    }

    body[data-text-scale="xl"] {
      --text-scale: 1.3;
    }

    .visually-hidden:where(:not(:focus-within, :active)) {
      position: absolute !important;
      clip-path: inset(50%) !important;
      overflow: hidden !important;
      width: 1px !important;
      height: 1px !important;
      margin: -1px !important;
      padding: 0 !important;
      border: 0 !important;
      white-space: nowrap !important;
    }

    .skip-link:focus-visible {
      position: fixed;
      top: 12px;
      left: 12px;
      z-index: 100;
      padding: 10px 16px;
      background: var(--accent);
      color: #fff;
      font-weight: 700;
      border-radius: var(--radius-sm);
      text-decoration: none;
      box-shadow: var(--shadow-md);
    }

    html[lang="te"] body {
      font-family: var(--font-telugu);
      /* Telugu conjuncts (ottulu) need a touch more size+leading than Latin text
         to stay crisp at the same visual weight; the A/A+/A++ --text-scale
         multiplier still applies on top of this 10% bump. */
      font-size: calc(1.1rem * var(--text-scale));
      line-height: 1.7;
    }

    a {
      color: var(--accent);
      text-decoration-thickness: 1.5px;
      text-underline-offset: 2px;
    }

    a:hover {
      color: var(--accent-hover);
    }

    :focus-visible {
      outline: 2.5px solid var(--focus);
      outline-offset: 2px;
    }

    .container {
      width: 100%;
      max-width: 1240px;
      margin: 0 auto;
      padding: 0 20px;
    }

    /* Header */
    .site-header {
      background: var(--header-surface);
      border-bottom: 1px solid var(--border);
      padding: 20px 0 18px;
    }

    .header-inner {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 16px;
    }

    .brand {
      display: flex;
      align-items: center;
      gap: 14px;
      min-width: 0;
      text-decoration: none;
      color: inherit;
      border-radius: var(--radius-md);
      padding: 2px 4px 2px 2px;
      margin: -2px -4px -2px -2px;
      transition: opacity 0.14s ease;
    }

    .brand:hover {
      color: inherit;
    }

    .brand:hover .brand-mark {
      transform: translateY(-1px);
      filter: brightness(1.08);
    }

    .brand:hover #siteTitle {
      color: var(--accent);
    }

    .brand-mark {
      width: 46px;
      height: 46px;
      border-radius: 12px;
      background: var(--monogram-bg);
      color: var(--monogram-text);
      display: grid;
      place-items: center;
      font-family: var(--font-display);
      font-size: 22px;
      font-weight: 700;
      flex-shrink: 0;
      box-shadow: var(--shadow-sm);
    }

    .brand-text {
      min-width: 0;
    }

    #siteTitle {
      margin: 0;
      font-family: var(--font-display);
      font-size: clamp(1.3rem, 2.5vw, 1.75rem);
      line-height: 1.3;
      color: var(--text);
      font-weight: 700;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }

    #siteSubtitle {
      margin: 2px 0 0;
      font-family: var(--font-sans);
      font-size: 0.82rem;
      color: var(--text-muted);
      line-height: 1.4;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }

    @media (max-width: 640px) {
      #siteSubtitle { display: none; }
    }

    .header-controls {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 10px;
      flex-shrink: 0;
      max-width: 100%;
    }

    /* Language & Text Size Toggles */
    .lang-toggle,
    .size-toggle {
      display: inline-flex;
      background: var(--bg-subtle);
      border: 1px solid var(--border);
      border-radius: 999px;
      padding: 3px;
      gap: 2px;
      flex-shrink: 0;
    }

    .lang-btn,
    .size-btn {
      appearance: none;
      border: 0;
      background: transparent;
      color: var(--text-muted);
      font-family: var(--font-telugu);
      font-size: calc(0.9rem * var(--text-scale));
      font-weight: 600;
      min-block-size: 36px;
      padding: 6px 15px;
      border-radius: 999px;
      cursor: pointer;
      transition: background-color 0.15s ease, color 0.15s ease, box-shadow 0.15s ease;
    }

    .size-btn {
      min-inline-size: 38px;
      padding: 6px 11px;
      font-family: var(--font-sans);
      font-size: 0.9rem;
    }

    .size-btn[data-scale="lg"] {
      font-size: 1rem;
    }

    .size-btn[data-scale="xl"] {
      font-size: 1.12rem;
    }

    .lang-btn:hover,
    .size-btn:hover {
      color: var(--text);
    }

    .lang-btn[aria-pressed="true"],
    .size-btn[aria-pressed="true"] {
      background: var(--surface);
      color: var(--accent);
      box-shadow: var(--shadow-sm);
    }

    /* Intro & Source Attribution -- folded into the header as a slim, muted
       disclosure line (collapsed by default) rather than its own bordered
       banner, since its content otherwise duplicates the subtitle above it. */
    .intro-card {
      margin-top: 2px;
    }

    .intro-card[open] {
      background: var(--surface-warm);
      border: 1px solid var(--border);
      border-left: 3.5px solid var(--accent);
      border-radius: var(--radius-md);
      padding: 10px 18px;
      box-shadow: var(--shadow-sm);
      margin-top: 10px;
    }

    .intro-summary-line {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
      cursor: pointer;
      list-style: none;
      font-size: calc(0.92rem * var(--text-scale));
      font-weight: 500;
      color: var(--text-muted);
      padding: 2px 0;
    }

    .intro-summary-line:hover,
    .intro-summary-line:focus-visible {
      color: var(--text);
    }

    .intro-card[open] .intro-summary-line {
      font-weight: 600;
      color: var(--text);
    }

    .intro-summary-line::-webkit-details-marker {
      display: none;
    }

    .intro-chevron {
      flex-shrink: 0;
      color: var(--text-muted);
      transition: transform 0.15s ease;
    }

    .intro-card[open] .intro-chevron {
      transform: rotate(180deg);
    }

    .intro-body {
      display: flex;
      flex-direction: column;
      gap: 6px;
      padding-top: 8px;
    }

    .intro-card p {
      margin: 0;
      font-size: calc(0.92rem * var(--text-scale));
      line-height: 1.58;
      color: var(--text);
    }

    .intro-card .intro-source {
      font-size: calc(0.86rem * var(--text-scale));
      color: var(--text-muted);
    }

    /* Sticky Controls Bar */
    .controls-bar {
      position: sticky;
      top: 0;
      z-index: 20;
      background: var(--controls-bg);
      backdrop-filter: blur(10px);
      -webkit-backdrop-filter: blur(10px);
      border-bottom: 1px solid var(--border);
      padding: 14px 0 12px;
    }

    .controls-grid {
      display: flex;
      gap: 10px;
      align-items: center;
    }

    .controls-grid .search-wrap {
      flex: 1 1 auto;
      min-width: 0;
    }

    .filters-toggle-btn {
      flex-shrink: 0;
      display: inline-flex;
      align-items: center;
      gap: 8px;
      min-block-size: 44px;
      padding: 10px 16px;
      border: 1.5px solid var(--border-strong);
      border-radius: var(--radius-md);
      background: var(--surface);
      color: var(--text);
      font-family: var(--font-telugu);
      font-size: calc(0.94rem * var(--text-scale));
      font-weight: 600;
      cursor: pointer;
    }

    .filters-toggle-btn:hover {
      background: var(--bg-subtle);
    }

    .filters-toggle-btn[aria-expanded="true"] {
      border-color: var(--accent);
      color: var(--accent);
    }

    .filters-active-badge {
      display: inline-grid;
      place-items: center;
      min-width: 20px;
      height: 20px;
      padding: 0 6px;
      border-radius: 999px;
      background: var(--accent);
      color: #fff;
      font-size: 0.74rem;
      font-weight: 700;
      line-height: 1;
    }

    .filters-panel {
      margin-top: 12px;
      padding-top: 2px;
      border-top: 1px solid var(--border);
    }

    .search-wrap {
      position: relative;
      display: flex;
      align-items: center;
    }

    .search-icon {
      position: absolute;
      left: 14px;
      width: 18px;
      height: 18px;
      color: var(--text-soft);
      pointer-events: none;
    }

    .search-input {
      width: 100%;
      min-block-size: 44px;
      padding: 10px 42px 10px 42px;
      border: 1.5px solid var(--border-strong);
      border-radius: var(--radius-md);
      background: var(--surface);
      color: var(--text);
      font-family: var(--font-telugu);
      font-size: calc(0.98rem * var(--text-scale));
      transition: border-color 0.15s ease, box-shadow 0.15s ease;
    }

    .search-input::placeholder {
      color: var(--text-soft);
    }

    .search-input::-webkit-search-cancel-button,
    .search-input::-webkit-search-decoration {
      -webkit-appearance: none;
      appearance: none;
    }

    .search-input:focus {
      outline: none;
      border-color: var(--accent);
      box-shadow: 0 0 0 3px rgba(166, 58, 23, 0.14);
    }

    .clear-search {
      position: absolute;
      right: 6px;
      min-inline-size: 32px;
      min-block-size: 32px;
      border: 0;
      border-radius: 50%;
      background: transparent;
      color: var(--text-soft);
      cursor: pointer;
      display: none;
      place-items: center;
      font-size: 20px;
      line-height: 1;
    }

    .clear-search.visible {
      display: grid;
    }

    .clear-search:hover {
      background: var(--bg-subtle);
      color: var(--text);
    }

    .control-select {
      width: 100%;
      min-block-size: 44px;
      padding: 10px 14px;
      border: 1.5px solid var(--border-strong);
      border-radius: var(--radius-md);
      background-color: var(--surface);
      color: var(--text);
      font-family: var(--font-telugu);
      font-size: calc(0.94rem * var(--text-scale));
      font-weight: 500;
      cursor: pointer;
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }

    .control-select:focus {
      outline: none;
      border-color: var(--accent);
      box-shadow: 0 0 0 3px rgba(166, 58, 23, 0.14);
    }

    /* Quick-view pills and format pills share one horizontally-scrollable row,
       separated by a divider, instead of stacking as two full rows. */
    .chips-row {
      display: flex;
      align-items: center;
      gap: 10px;
      overflow-x: auto;
      padding: 10px 0 2px;
      scrollbar-width: thin;
    }

    .chip-group {
      display: flex;
      gap: 7px;
      flex-shrink: 0;
    }

    .collections-showcase {
      margin-bottom: 20px;
    }

    /* One horizontal row merges Spotlight and the 11 collection shelves into
       a single selector -- picking among them is one decision, not two
       separate systems (a home-tab choice, then an 8-card grid to scan).
       Fixed-width, icon-on-top tiles (rather than text-length-driven pills)
       so more choices fit in the same horizontal space before scrolling.
       Saved lives in the header now, so this strip is just Spotlight + 11
       shelves (12 tiles); sized so all 12 fit inside the 1200px desktop
       container (12*90 + 11*8 = 1168px) with zero horizontal cutoff, while
       still scrolling smoothly on narrower/tablet/mobile screens. */
    .home-selector {
      display: flex;
      align-items: flex-start;
      gap: 8px;
      overflow-x: auto;
      padding: 2px 0 16px;
      scrollbar-width: thin;
    }

    .home-selector-tile {
      appearance: none;
      flex-shrink: 0;
      width: 90px;
      display: flex;
      flex-direction: column;
      align-items: center;
      gap: 6px;
      padding: 12px 6px 10px;
      border: 1.5px solid var(--border-strong);
      border-radius: 14px;
      background: var(--surface);
      color: var(--text);
      font-family: var(--font-telugu);
      cursor: pointer;
      transition: border-color 0.14s ease, background-color 0.14s ease, color 0.14s ease;
    }

    .home-selector-tile:hover {
      border-color: var(--accent-border);
      background: var(--bg-subtle);
    }

    .home-selector-tile[aria-pressed="true"] {
      border-color: var(--accent);
      background: var(--accent-soft);
      color: var(--accent);
    }

    .home-selector-icon {
      font-size: 1.6rem;
      line-height: 1;
    }

    /* Spotlight tile reuses the small inline SPOTLIGHT_SVG (sized for card
       badges) here, so it needs upsizing to match the other tiles' 48px art. */
    .home-selector-icon svg {
      width: 1.6rem;
      height: 1.6rem;
    }

    .home-selector-art {
      width: 48px;
      height: 48px;
      border-radius: 50%;
      border: 1px solid var(--border);
      object-fit: cover;
      flex-shrink: 0;
      background: #faf6f0;
    }

    .home-selector-label {
      font-weight: 600;
      font-size: calc(0.74rem * var(--text-scale));
      line-height: 1.22;
      text-align: center;
    }

    /* The 11 shelf tiles share one label height (tallest label's 3 lines)
       so shorter two-line names don't leave their tile visibly shorter --
       Spotlight is deliberately exempt, it's a different kind of choice
       and reading shorter is fine. (Saved moved to the header, see
       .saved-toggle-btn, so it's no longer part of this strip at all.) */
    .home-selector-tile[data-group-id] .home-selector-label {
      display: flex;
      align-items: center;
      min-height: 3.66em;
    }

    /* Saved toggle lives in the header now (not the shelf strip) so it stays
       visible on every screen without competing with shelf tiles for space. */
    .saved-toggle-btn {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      appearance: none;
      border: 1px solid var(--border);
      background: var(--bg-subtle);
      color: var(--text-muted);
      font-family: var(--font-telugu);
      font-size: calc(0.9rem * var(--text-scale));
      font-weight: 600;
      min-block-size: 36px;
      padding: 6px 14px;
      border-radius: 999px;
      cursor: pointer;
      flex-shrink: 0;
      transition: border-color 0.15s ease, background-color 0.15s ease, color 0.15s ease;
    }

    .saved-toggle-btn:hover {
      border-color: var(--gold);
      color: var(--gold);
    }

    .saved-toggle-btn[aria-pressed="true"] {
      background: var(--gold);
      border-color: var(--gold);
      color: #fff;
    }

    .theme-toggle-btn {
      appearance: none;
      border: 1px solid var(--border);
      background: var(--bg-subtle);
      color: var(--text-muted);
      min-inline-size: 36px;
      min-block-size: 36px;
      border-radius: var(--radius-sm);
      cursor: pointer;
      display: inline-grid;
      place-items: center;
      flex-shrink: 0;
      transition: background-color 0.14s ease, color 0.14s ease, border-color 0.14s ease;
    }

    .theme-toggle-btn:hover {
      border-color: var(--border-strong);
      color: var(--text);
    }

    .theme-toggle-btn svg {
      display: block;
    }

    .theme-toggle-btn .icon-sun { display: none; }
    [data-theme="dark"] .theme-toggle-btn .icon-moon { display: none; }
    [data-theme="dark"] .theme-toggle-btn .icon-sun { display: block; }

    .confirmed-open-chip {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      appearance: none;
      border: 1px solid var(--rights-open-border);
      background: var(--rights-open-bg);
      color: var(--rights-open-text);
      font-family: var(--font-sans);
      font-size: calc(0.82rem * var(--text-scale));
      font-weight: 600;
      min-block-size: 36px;
      padding: 6px 14px;
      border-radius: 999px;
      cursor: pointer;
      flex-shrink: 0;
      white-space: nowrap;
      transition: filter 0.15s ease, outline-color 0.15s ease;
    }

    .confirmed-open-chip:hover {
      filter: brightness(1.08);
    }

    .confirmed-open-chip[aria-pressed="true"] {
      outline: 2px solid var(--rights-open-text);
      outline-offset: 1px;
    }

    .sub-chips {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 7px;
      padding: 11px 14px;
      margin-top: 12px;
      background: var(--surface-warm);
      border: 1px solid var(--border);
      border-left: 3.5px solid var(--accent);
      border-radius: var(--radius-md);
      box-shadow: var(--shadow-sm);
    }

    .chip {
      appearance: none;
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--text-muted);
      font-family: var(--font-telugu);
      font-size: calc(0.84rem * var(--text-scale));
      font-weight: 500;
      min-block-size: 34px;
      padding: 5px 13px;
      border-radius: 999px;
      white-space: nowrap;
      cursor: pointer;
      transition: all 0.15s ease;
    }

    .sub-chips .chip {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      font-size: calc(0.83rem * var(--text-scale));
      min-block-size: 34px;
      padding: 5px 13px;
      background: var(--bg);
    }

    .sub-chip-icon {
      display: inline-grid;
      place-items: center;
      width: 18px;
      height: 18px;
      border-radius: 50%;
      background: color-mix(in srgb, var(--cat-color, var(--accent)) 13%, transparent);
      color: var(--cat-color, var(--accent));
      flex-shrink: 0;
    }

    .sub-chips .chip[aria-pressed="true"] {
      background: var(--accent);
      border-color: var(--accent);
      color: #fff;
    }

    .sub-chips .chip[aria-pressed="true"] .sub-chip-icon {
      background: rgba(255, 255, 255, 0.22);
      color: #fff;
    }

    /* 1-sentence bilingual orientation guide for the selected sub-category */
    .category-note {
      margin-top: 10px;
      padding: 11px 15px;
      background: var(--surface-warm);
      border: 1px solid var(--border);
      border-radius: var(--radius-md);
      display: flex;
      align-items: flex-start;
      gap: 12px;
      box-shadow: var(--shadow-sm);
    }

    .category-note-icon {
      width: 34px;
      height: 34px;
      border-radius: 9px;
      background: var(--cat-color, var(--accent));
      color: #fdf6ea;
      display: grid;
      place-items: center;
      flex-shrink: 0;
      margin-top: 1px;
    }

    .category-note-icon svg {
      width: 17px;
      height: 17px;
    }

    .category-note-body {
      min-width: 0;
      flex: 1;
    }

    .category-note-title {
      margin: 0 0 2px;
      font-family: var(--font-display);
      font-size: calc(0.92rem * var(--text-scale));
      font-weight: 700;
      color: var(--text);
    }

    .category-note-text {
      margin: 0;
      font-family: var(--font-telugu);
      font-size: calc(0.86rem * var(--text-scale));
      line-height: 1.5;
      color: var(--text-muted);
    }

    .chip:hover {
      border-color: var(--accent-border);
      color: var(--accent);
      background: var(--accent-soft);
    }

    .chip[aria-pressed="true"] {
      background: var(--accent);
      border-color: var(--accent);
      color: #fff;
    }

    .chip.chip-parent-active {
      border-color: var(--accent);
      background: var(--accent-soft);
      color: var(--accent);
      font-weight: 600;
    }

    /* Main content */
    main {
      flex: 1;
      padding: 18px 0 48px;
    }

    .results-meta {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
      margin-bottom: 16px;
      color: var(--text-muted);
      font-size: 0.92rem;
    }

    .results-sort {
      flex-shrink: 0;
      width: auto;
      min-block-size: 36px;
      padding: 6px 30px 6px 12px;
      font-size: calc(0.86rem * var(--text-scale));
    }

    .results-count strong {
      color: var(--text);
      font-weight: 700;
    }

    .reset-filters-btn {
      appearance: none;
      flex-shrink: 0;
      border: 1px solid var(--border-strong);
      background: var(--surface);
      color: var(--accent);
      font-family: var(--font-telugu);
      font-size: 0.85rem;
      font-weight: 600;
      min-block-size: 44px;
      padding: 5px 14px;
      border-radius: 999px;
      cursor: pointer;
      display: none;
    }

    /* Lives in the same flex row as search + Filters, so appearing/
       disappearing only reflows that row's own width, never the page's
       vertical layout below the sticky controls bar. */
    .reset-filters-btn.visible {
      display: inline-flex;
      align-items: center;
      gap: 6px;
    }

    .reset-filters-btn:hover {
      background: var(--accent-soft);
      border-color: var(--accent-border);
    }

    /* Book Grid */
    .books-grid {
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(340px, 1fr));
      gap: 16px;
    }

    .book-card {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius-md);
      padding: 15px 16px;
      display: flex;
      flex-direction: column;
      justify-content: space-between;
      gap: 12px;
      box-shadow: var(--shadow-sm);
      transition: transform 0.14s ease, box-shadow 0.14s ease, border-color 0.14s ease;
    }

    .book-card:hover {
      transform: translateY(-1px);
      box-shadow: var(--shadow-md);
      border-color: var(--border-strong);
      background: var(--surface-hover);
    }

    /* Defer rendering only for cards strictly below the initial viewport */
    .book-card.deferred-card {
      content-visibility: auto;
      contain-intrinsic-size: auto none auto 264px;
    }

    .card-body {
      display: flex;
      align-items: flex-start;
      gap: 14px;
      flex: 1;
    }

    /* Miniature Category-Themed Book Cover (authentic 5:7 hardcover ratio) */
    .book-cover {
      position: relative;
      appearance: none;
      border: 0;
      width: 86px;
      height: 120px;
      flex-shrink: 0;
      border-radius: 3px 7px 7px 3px;
      background: linear-gradient(155deg, var(--cover-start, #9e3218) 0%, var(--cover-end, #6e1e0d) 100%);
      color: #fdf6ea;
      padding: 10px 8px 9px 13px;
      display: flex;
      flex-direction: column;
      justify-content: space-between;
      align-items: center;
      text-align: center;
      cursor: pointer;
      overflow: hidden;
      box-shadow:
        inset 6px 0 0 rgba(0, 0, 0, 0.24),
        inset 7px 0 0 rgba(255, 236, 199, 0.22),
        2px 4px 10px rgba(31, 25, 21, 0.2),
        inset 0 0 0 1px rgba(255, 240, 212, 0.16);
      transition: transform 0.16s ease, box-shadow 0.16s ease;
    }

    .book-cover::before {
      content: '';
      position: absolute;
      inset: 5px 5px 5px 11px;
      border: 1px solid rgba(255, 238, 204, 0.28);
      border-radius: 2px 5px 5px 2px;
      pointer-events: none;
    }

    .book-cover::after {
      content: '';
      position: absolute;
      inset: 0;
      background: radial-gradient(circle at 75% 18%, rgba(255, 244, 214, 0.16), transparent 60%);
      pointer-events: none;
    }

    .book-card:hover .book-cover {
      transform: translateY(-2px) rotate(-0.6deg);
      box-shadow:
        inset 7px 0 0 rgba(0, 0, 0, 0.24),
        inset 8px 0 0 rgba(255, 236, 199, 0.26),
        4px 7px 16px rgba(31, 25, 21, 0.24),
        inset 0 0 0 1px rgba(255, 240, 212, 0.24);
    }

    .cover-icon {
      position: relative;
      z-index: 1;
      width: 24px;
      height: 24px;
      border-radius: 50%;
      background: rgba(255, 243, 218, 0.14);
      border: 1px solid rgba(255, 243, 218, 0.28);
      display: grid;
      place-items: center;
      color: #fde8be;
      flex-shrink: 0;
    }

    .cover-title {
      position: relative;
      z-index: 1;
      max-width: 100%;
      max-height: 3.15rem;
      font-family: var(--font-display);
      font-size: 0.72rem;
      font-weight: 600;
      line-height: 1.38;
      color: #fff9ee;
      display: -webkit-box;
      -webkit-line-clamp: 3;
      -webkit-box-orient: vertical;
      overflow: hidden;
      overflow-wrap: anywhere;
      word-break: break-word;
      text-shadow: 0 1px 2px rgba(0, 0, 0, 0.28);
    }

    .cover-rule {
      position: relative;
      z-index: 1;
      width: 28px;
      height: 1.5px;
      border-radius: 2px;
      background: rgba(253, 232, 190, 0.55);
      flex-shrink: 0;
    }

    .book-cover.has-real-cover {
      padding: 0;
    }

    .book-cover.has-real-cover::before {
      border-color: rgba(255, 255, 255, 0.18);
      z-index: 2;
    }

    .book-cover.has-real-cover::after {
      background: linear-gradient(90deg, rgba(0, 0, 0, 0.24) 0px, rgba(0, 0, 0, 0.14) 5px, rgba(255, 255, 255, 0.18) 7px, transparent 12px);
      z-index: 2;
    }

    .cover-img {
      position: absolute;
      inset: 0;
      width: 100%;
      height: 100%;
      object-fit: cover;
      object-position: top center;
      display: block;
      z-index: 1;
    }

    .card-content {
      flex: 1;
      min-width: 0;
      display: flex;
      flex-direction: column;
      justify-content: space-between;
      gap: 10px;
    }

    .card-top {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
    }

    .cat-badge {
      appearance: none;
      border: 1px solid var(--accent-border);
      background: var(--accent-soft);
      color: var(--accent);
      font-family: var(--font-telugu);
      font-size: 0.78rem;
      font-weight: 600;
      padding: 3px 10px;
      border-radius: 999px;
      cursor: pointer;
      max-width: 78%;
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
      text-align: left;
    }

    .cat-badge:hover {
      background: var(--accent);
      color: #fff;
      border-color: var(--accent);
    }

    .format-badge {
      display: inline-flex;
      align-items: center;
      font-size: 0.68rem;
      font-weight: 700;
      text-transform: uppercase;
      letter-spacing: 0.04em;
      padding: 3px 9px;
      border-radius: 999px;
      white-space: nowrap;
      background: var(--bg-subtle);
      color: var(--text-muted);
      border: 1px solid var(--border-strong);
    }

    .format-badge-essay { background: #eaeef8; color: #33488f; border-color: #c9d3f0; }
    .format-badge-audio { background: #fdf0ea; color: var(--accent); border-color: var(--accent-border); }
    .format-badge-photo { background: #e9f1ea; color: #2e6b3a; border-color: #bfe0c6; }
    [data-theme="dark"] .format-badge-essay { background: #202a44; color: #9bb0ea; border-color: #35406b; }
    [data-theme="dark"] .format-badge-photo { background: #1f3322; color: #7fcf8f; border-color: #2d4a32; }

    .spotlight-badge {
      display: inline-flex;
      align-items: center;
      justify-content: center;
      color: var(--gold);
      line-height: 1;
      cursor: help;
    }

    /* Both home sections are always on screen together now (no tab to switch
       between them), so each needs its own heading to say what it is. */
    .section-heading {
      margin: 0 0 0.2rem;
      font-family: var(--font-display);
      font-weight: 700;
      font-size: calc(1.05rem * var(--text-scale));
      color: var(--text);
    }

    .spotlight-section { margin-bottom: 2rem; }
    .spotlight-sub { color: var(--text-soft); margin: 0.2rem 0 0.9rem; font-size: calc(0.84rem * var(--text-scale)); }
    .spotlight-grid { margin-bottom: 0; }
    .spotlight-empty { color: var(--text-muted); font-size: 0.92rem; padding: 1rem 0; }

    /* Small per-format badge on the cover corner -- a different motif for
       audio/essay/photo items so a grid can be scanned by format, not just
       by the category icon/color (which signals genre, not format). */
    .cover-format-overlay {
      position: absolute;
      z-index: 2;
      bottom: 10px;
      right: 10px;
      width: 30px;
      height: 30px;
      border-radius: 50%;
      background: rgba(0, 0, 0, 0.55);
      color: #fff;
      display: flex;
      align-items: center;
      justify-content: center;
      font-size: 0.8rem;
      backdrop-filter: blur(2px);
    }

    .preview-media {
      display: flex;
      align-items: center;
      justify-content: center;
      width: 100%;
      min-height: 160px;
      padding: 24px;
    }

    .preview-audio {
      width: 100%;
      max-width: 480px;
    }

    .preview-photo {
      max-width: 100%;
      max-height: 60vh;
      border-radius: 10px;
      object-fit: contain;
    }

    .catalog-num {
      font-size: 0.78rem;
      font-weight: 600;
      color: var(--text-soft);
      font-variant-numeric: tabular-nums;
      flex-shrink: 0;
    }

    .card-top-right {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      flex-shrink: 0;
    }

    .btn-icon {
      appearance: none;
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--text-soft);
      min-inline-size: 36px;
      min-block-size: 36px;
      border-radius: var(--radius-sm);
      cursor: pointer;
      display: inline-grid;
      place-items: center;
      flex-shrink: 0;
      transition: background-color 0.14s ease, color 0.14s ease, border-color 0.14s ease;
    }

    .btn-icon:hover {
      background: var(--bg-subtle);
      color: var(--text);
      border-color: var(--border-strong);
    }

    .btn-bookmark[aria-pressed="true"] {
      background: var(--gold-soft);
      border-color: #dec48e;
      color: var(--gold);
    }

    .btn-bookmark[aria-pressed="true"] svg {
      fill: currentColor;
    }

    .btn-share-card {
      height: auto;
      width: 38px;
      border-color: var(--border-strong);
    }

    .btn-ask-ai {
      height: auto;
      width: 38px;
      border-color: var(--border-strong);
      text-decoration: none;
    }

    .btn-share-card.copied,
    .btn-modal-action.copied {
      background: #ecf7ef;
      border-color: #9ed4ad;
      color: #1f6b3a;
    }

    .btn-modal-action {
      appearance: none;
      border: 1px solid var(--border-strong);
      border-radius: var(--radius-sm);
      background: var(--surface);
      color: var(--text);
      font-family: var(--font-telugu);
      font-size: 0.84rem;
      font-weight: 600;
      padding: 8px 11px;
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      gap: 5px;
      white-space: nowrap;
      transition: background-color 0.14s ease, border-color 0.14s ease, color 0.14s ease;
    }

    .btn-modal-action:hover {
      background: var(--bg-subtle);
      border-color: var(--text-soft);
    }

    .btn-modal-action.btn-bookmark[aria-pressed="true"] {
      background: var(--gold-soft);
      border-color: #dec48e;
      color: var(--gold);
    }

    /* Toast notification */
    .toast {
      position: fixed;
      left: 50%;
      bottom: 24px;
      transform: translate(-50%, 16px);
      background: #1f1915;
      color: #fff;
      font-family: var(--font-telugu);
      font-size: 0.88rem;
      font-weight: 500;
      padding: 10px 18px;
      border-radius: 999px;
      box-shadow: 0 10px 28px rgba(20, 14, 10, 0.28);
      opacity: 0;
      pointer-events: none;
      z-index: 60;
      transition: opacity 0.18s ease, transform 0.18s ease;
    }

    .toast.visible {
      opacity: 1;
      transform: translate(-50%, 0);
    }

    /* Back to top */
    .back-to-top {
      position: fixed;
      right: 20px;
      bottom: 24px;
      width: 44px;
      height: 44px;
      border-radius: 50%;
      border: 1px solid var(--border-strong);
      background: var(--surface);
      color: var(--text);
      box-shadow: var(--shadow-md);
      cursor: pointer;
      display: grid;
      place-items: center;
      opacity: 0;
      pointer-events: none;
      transform: translateY(10px);
      z-index: 30;
      transition: opacity 0.18s ease, transform 0.18s ease, background-color 0.14s ease;
    }

    .back-to-top.visible {
      opacity: 1;
      pointer-events: auto;
      transform: translateY(0);
    }

    .back-to-top:hover {
      background: var(--accent);
      border-color: var(--accent);
      color: #fff;
    }

    .card-titles {
      display: flex;
      flex-direction: column;
      gap: 4px;
    }

    .title-primary {
      margin: 0;
      font-family: var(--font-telugu);
      font-size: calc(1.08rem * var(--text-scale));
      font-weight: 700;
      line-height: 1.48;
      color: var(--text);
      overflow-wrap: anywhere;
    }

    .title-secondary {
      margin: 0;
      font-family: var(--font-sans);
      font-size: calc(0.87rem * var(--text-scale));
      color: var(--text-muted);
      line-height: 1.42;
      overflow-wrap: anywhere;
    }

    .book-author-row {
      margin: 2px 0 0;
      display: flex;
      flex-wrap: wrap;
      align-items: baseline;
      gap: 4px 6px;
      line-height: 1.4;
    }

    .book-author-btn {
      appearance: none;
      border: 0;
      background: transparent;
      padding: 2px 0;
      margin: 0;
      font-family: var(--font-telugu);
      font-size: calc(0.82rem * var(--text-scale));
      font-weight: 600;
      color: var(--gold);
      text-align: left;
      cursor: pointer;
      text-decoration: underline;
      text-decoration-color: rgba(140, 90, 18, 0.32);
      text-underline-offset: 2px;
      overflow-wrap: anywhere;
    }

    .book-author-btn:hover {
      color: var(--accent);
      text-decoration-color: var(--accent);
    }

    .book-author-prefix {
      font-weight: 400;
      opacity: 0.72;
      text-decoration: none;
    }

    .book-year {
      font-family: var(--font-sans);
      font-size: calc(0.79rem * var(--text-scale));
      font-weight: 600;
      color: var(--text-soft);
      font-variant-numeric: tabular-nums;
      white-space: nowrap;
    }

    .book-desc-wrap {
      margin: 4px 0 0;
    }

    .book-desc {
      margin: 0;
      font-family: var(--font-telugu);
      font-size: calc(0.85rem * var(--text-scale));
      color: var(--text-muted);
      line-height: 1.52;
      display: -webkit-box;
      -webkit-line-clamp: 3;
      -webkit-box-orient: vertical;
      overflow: hidden;
    }

    .book-desc.expanded {
      display: block;
      -webkit-line-clamp: unset;
      overflow: visible;
    }

    .btn-desc-toggle {
      appearance: none;
      border: 0;
      background: transparent;
      padding: 2px 0;
      margin-top: 2px;
      font-family: var(--font-telugu);
      font-size: calc(0.8rem * var(--text-scale));
      font-weight: 600;
      color: var(--accent);
      cursor: pointer;
    }

    .btn-desc-toggle:hover {
      text-decoration: underline;
      text-underline-offset: 2px;
    }

    .modal-desc {
      margin: 6px 0 0;
      font-family: var(--font-telugu);
      font-size: calc(0.88rem * var(--text-scale));
      color: var(--text);
      line-height: 1.52;
    }

    .card-footer {
      display: flex;
      flex-direction: column;
      gap: 10px;
      padding-top: 8px;
      border-top: 1px solid var(--bg-subtle);
    }

    /* Source pill + page count / file size now share one row -- a reader
       browsing the grid rarely needs the source name at a glance, so it no
       longer claims its own line (the icon+pill still carries it, truncated,
       with the full name in a tooltip). */
    .book-stats {
      display: flex;
      flex-direction: row;
      align-items: center;
      flex-wrap: wrap;
      gap: 6px;
      font-size: 0.83rem;
      color: var(--text-muted);
      font-variant-numeric: tabular-nums;
    }

    .stat-item {
      display: inline-flex;
      align-items: center;
      gap: 4px;
    }

    /* Rights/provenance pills live in their own flex-wrap row with a fixed gap
       (never space-between) so a variable number of pills across different
       cards never shifts any other element's position. */
    .card-badges {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 5px;
    }

    .rights-pill,
    .prov-pill {
      display: inline-flex;
      align-items: center;
      gap: 3px;
      font-family: var(--font-sans);
      font-size: 0.72rem;
      font-weight: 600;
      line-height: 1.3;
      padding: 2px 8px;
      border-radius: 999px;
      border: 1px solid transparent;
      white-space: nowrap;
    }

    .rights-pill--open { background: var(--rights-open-bg); border-color: var(--rights-open-border); color: var(--rights-open-text); }
    .rights-pill--link-only { background: var(--rights-linkonly-bg); border-color: var(--rights-linkonly-border); color: var(--rights-linkonly-text); }
    .rights-pill--restricted { background: var(--rights-restricted-bg); border-color: var(--rights-restricted-border); color: var(--rights-restricted-text); }
    .prov-pill--human { background: var(--prov-human-bg); border-color: var(--prov-human-border); color: var(--prov-human-text); }
    .prov-pill--source-api { background: var(--prov-sourceapi-bg); border-color: var(--prov-sourceapi-border); color: var(--prov-sourceapi-text); }
    .prov-pill--ai { background: var(--prov-ai-bg); border-color: var(--prov-ai-border); color: var(--prov-ai-text); }

    /* Distinct pill shape for every source regardless of how long its full
       name is; min-width: 0 lets it actually shrink (and ellipsis-truncate)
       when it shares the row with the page/size stats instead of overflowing. */
    .stat-source {
      min-width: 0;
      flex: 0 1 auto;
      max-width: 55%;
      background: var(--bg-subtle);
      border-radius: 999px;
      padding: 3px 7px 3px 6px;
    }

    .stat-source-label {
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }

    .card-actions {
      display: flex;
      gap: 8px;
    }

    .btn-read {
      flex: 1;
      appearance: none;
      border: 0;
      border-radius: var(--radius-sm);
      background: var(--accent);
      color: #fff;
      font-family: var(--font-telugu);
      font-size: calc(0.88rem * var(--text-scale));
      font-weight: 600;
      min-block-size: 40px;
      padding: 9px 12px;
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      gap: 6px;
      transition: background-color 0.14s ease;
    }

    .btn-read:hover {
      background: var(--accent-hover);
    }

    .btn-drive {
      appearance: none;
      border: 1px solid var(--border-strong);
      border-radius: var(--radius-sm);
      background: var(--surface);
      color: var(--text);
      font-family: var(--font-telugu);
      font-size: calc(0.85rem * var(--text-scale));
      font-weight: 600;
      min-block-size: 40px;
      padding: 9px 12px;
      text-decoration: none;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      gap: 5px;
      white-space: nowrap;
      transition: background-color 0.14s ease, border-color 0.14s ease;
    }

    .btn-drive:hover {
      background: var(--bg-subtle);
      border-color: var(--text-soft);
      color: var(--text);
    }

    .modal-alt-sources {
      flex-basis: 100%;
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 6px;
    }

    .modal-alt-sources-label {
      font-size: 0.78rem;
      color: var(--text-muted);
    }

    .btn-alt-source {
      appearance: none;
      border: 1px solid var(--border);
      border-radius: 999px;
      background: var(--bg-subtle);
      color: var(--text);
      font-family: var(--font-telugu);
      font-size: 0.76rem;
      font-weight: 600;
      padding: 4px 10px;
      text-decoration: none;
      display: inline-flex;
      align-items: center;
      gap: 4px;
      white-space: nowrap;
      transition: background-color 0.14s ease, border-color 0.14s ease;
    }

    .btn-alt-source:hover {
      background: var(--bg);
      border-color: var(--text-soft);
    }

    .source-icon {
      border-radius: 3px;
      flex-shrink: 0;
      display: block;
    }

    .source-icon-fallback {
      flex-shrink: 0;
    }

    /* Load more */
    .load-more-wrap {
      display: flex;
      flex-direction: column;
      align-items: center;
      gap: 10px;
      margin-top: 28px;
    }

    .btn-load-more {
      appearance: none;
      border: 1.5px solid var(--accent);
      background: var(--surface);
      color: var(--accent);
      font-family: var(--font-telugu);
      font-size: 0.95rem;
      font-weight: 600;
      padding: 11px 28px;
      border-radius: 999px;
      cursor: pointer;
      transition: all 0.15s ease;
    }

    .btn-load-more:hover {
      background: var(--accent);
      color: #fff;
    }

    .empty-state {
      text-align: center;
      padding: 56px 20px;
      background: var(--surface);
      border: 1px dashed var(--border-strong);
      border-radius: var(--radius-lg);
      color: var(--text-muted);
    }

    .empty-state h2 {
      margin: 0 0 8px;
      color: var(--text);
      font-family: var(--font-telugu);
      font-size: 1.2rem;
    }

    /* Native Modal Dialog (per Modern Web Guidance) */
    dialog.preview-modal {
      width: min(96vw, 1040px);
      height: min(92vh, 860px);
      max-width: 1040px;
      max-height: 92vh;
      padding: 0;
      border: 1px solid var(--border);
      border-radius: var(--radius-lg);
      background: var(--surface);
      color: var(--text);
      box-shadow: var(--shadow-lg);
      overflow: hidden;
    }

    dialog.preview-modal[open] {
      display: flex;
      flex-direction: column;
    }

    dialog.preview-modal:modal {
      overscroll-behavior: contain;
    }

    dialog.preview-modal::backdrop {
      background: rgba(20, 14, 10, 0.62);
      backdrop-filter: blur(3px);
      overflow: hidden;
      overscroll-behavior: contain;
    }

    .modal-header {
      display: flex;
      align-items: flex-start;
      justify-content: space-between;
      gap: 14px;
      padding: 14px 18px;
      background: var(--surface-warm);
      border-bottom: 1px solid var(--border);
      flex-shrink: 0;
    }

    .modal-title-group {
      min-width: 0;
      flex: 1;
    }

    .modal-title-group h1 {
      margin: 0;
      font-family: var(--font-telugu);
      font-size: 1.08rem;
      line-height: 1.4;
      color: var(--text);
      font-weight: 700;
      overflow-wrap: anywhere;
    }

    .modal-subtitle {
      margin: 3px 0 0;
      font-size: 0.85rem;
      color: var(--text-muted);
      display: flex;
      flex-wrap: wrap;
      gap: 6px 12px;
      align-items: center;
    }

    .modal-actions {
      display: flex;
      align-items: center;
      gap: 8px;
      flex-shrink: 0;
    }

    .modal-close-form {
      margin: 0;
    }

    .btn-modal-close {
      appearance: none;
      border: 1px solid var(--border-strong);
      background: var(--surface);
      color: var(--text);
      width: 36px;
      height: 36px;
      border-radius: var(--radius-sm);
      font-size: 20px;
      line-height: 1;
      cursor: pointer;
      display: grid;
      place-items: center;
    }

    .btn-modal-close:hover {
      background: var(--bg-subtle);
    }

    .modal-body {
      position: relative;
      flex: 1;
      background: #2b2623;
      min-height: 0;
    }

    .preview-loading {
      position: absolute;
      inset: 0;
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      gap: 12px;
      color: #f3ece2;
      font-family: var(--font-telugu);
      font-size: 0.95rem;
      pointer-events: none;
      transition: opacity 0.2s ease;
    }

    .preview-loading.hidden {
      opacity: 0;
    }

    .preview-slow-hint {
      margin: 0;
      max-width: 320px;
      text-align: center;
      font-size: 0.85rem;
      color: #d9cfc2;
      pointer-events: auto;
    }

    .preview-slow-hint a {
      display: inline-block;
      margin-top: 6px;
      padding: 7px 14px;
      border-radius: var(--radius-sm);
      background: rgba(255, 255, 255, 0.14);
      border: 1px solid rgba(255, 255, 255, 0.32);
      color: #fff8ef;
      font-weight: 600;
      text-decoration: none;
    }

    .preview-slow-hint a:hover {
      background: rgba(255, 255, 255, 0.24);
    }

    .modal-source-row {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      justify-content: center;
      margin-top: 8px;
    }

    .modal-source-row a {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      white-space: nowrap;
      margin-top: 0;
    }

    .spinner {
      width: 32px;
      height: 32px;
      border: 3px solid rgba(255, 255, 255, 0.24);
      border-top-color: #fff;
      border-radius: 50%;
      animation: spin 0.75s linear infinite;
    }

    @keyframes spin {
      to { transform: rotate(360deg); }
    }

    .preview-iframe {
      position: relative;
      z-index: 1;
      width: 100%;
      height: 100%;
      border: 0;
      display: block;
      background: transparent;
    }

    .modal-footer {
      padding: 9px 18px;
      background: var(--bg);
      border-top: 1px solid var(--border);
      font-size: 0.82rem;
      color: var(--text-muted);
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
      flex-shrink: 0;
    }

    /* Footer */
    .site-footer {
      background: var(--bg-subtle);
      border-top: 1px solid var(--border);
      padding: 26px 0 30px;
      color: var(--text-muted);
      font-size: 0.85rem;
      line-height: 1.6;
    }

    .footer-inner {
      display: flex;
      flex-direction: column;
      gap: 8px;
      text-align: center;
      max-width: 860px;
      margin: 0 auto;
    }

    .footer-inner p {
      margin: 0;
    }

    .footer-creator {
      color: var(--text);
      font-weight: 500;
    }

    .footer-disclaimer {
      font-size: 0.81rem;
      color: var(--text-soft);
    }

    /* Responsive */
    @media (max-width: 560px) {
      .container {
        padding: 0 14px;
      }
      .intro-card[open] {
        padding: 10px 13px;
      }
      .reset-filters-label {
        display: none;
      }
      .reset-filters-btn.visible {
        padding: 5px 11px;
      }
      .filters-toggle-btn {
        padding: 10px 12px;
      }
      .controls-grid {
        flex-wrap: wrap;
      }
      .controls-grid .search-wrap {
        flex-basis: 100%;
      }
      .confirmed-open-chip {
        flex: 1 1 auto;
        justify-content: center;
      }
      .results-sort {
        width: 100%;
      }
      .books-grid {
        grid-template-columns: 1fr;
      }
      .book-cover {
        width: 76px;
        height: 108px;
      }
      dialog.preview-modal {
        width: 100vw;
        height: 100dvh;
        max-width: 100vw;
        max-height: 100dvh;
        border-radius: 0;
      }
      .modal-header {
        flex-wrap: wrap;
      }
    }

    /* Larger touch targets on touch screens (WCAG 2.5.8 / mobile & tablet comfort) */
    @media (pointer: coarse) {
      .btn-icon,
      .btn-modal-close,
      .clear-search {
        min-inline-size: 44px;
        min-block-size: 44px;
      }
      .chip,
      .lang-btn,
      .size-btn,
      .cat-badge {
        min-block-size: 40px;
      }
      .btn-read,
      .btn-drive,
      .btn-modal-action {
        min-block-size: 44px;
      }
    }

    /* Respect OS reduced-motion preference */
    @media (prefers-reduced-motion: reduce) {
      html {
        scroll-behavior: auto;
      }
      *, *::before, *::after {
        animation-duration: 0.01ms !important;
        animation-iteration-count: 1 !important;
        transition-duration: 0.01ms !important;
      }
      .book-card:hover,
      .book-card:hover .book-cover {
        transform: none;
      }
    }

    /* High Contrast / Forced Colors Mode support */
    @media (forced-colors: active) {
      .chip[aria-pressed="true"],
      .home-selector-tile[aria-pressed="true"],
      .lang-btn[aria-pressed="true"],
      .size-btn[aria-pressed="true"],
      .btn-bookmark[aria-pressed="true"] {
        border: 2px solid Highlight;
        forced-color-adjust: auto;
      }
      .book-card,
      .book-cover,
      .home-selector-tile,
      .intro-card,
      .search-input,
      .control-select {
        border: 1px solid CanvasText;
      }
      :focus-visible {
        outline: 3px solid Highlight;
        outline-offset: 2px;
      }
    }
  </style>
</head>
<body>
  <a href="#booksHeading" id="skipLink" class="skip-link visually-hidden">Skip to books</a>

  <header class="site-header">
    <div class="container header-inner">
      <a href="./" id="brandHomeLink" class="brand" aria-label="Telugu Literary Commons — Home (view full catalog)">
        <div class="brand-mark" aria-hidden="true">తె</div>
        <div class="brand-text">
          <h1 id="siteTitle">Telugu Literary Commons</h1>
          <p id="siteSubtitle"></p>
        </div>
      </a>
      <div class="header-controls">
        <div class="size-toggle" id="textSizeGroup" role="group" aria-label="Text size">
          <button type="button" class="size-btn" data-scale="md" aria-pressed="true" aria-label="Standard text size" title="Standard text size">A</button>
          <button type="button" class="size-btn" data-scale="lg" aria-pressed="false" aria-label="Large text size" title="Large text size">A+</button>
          <button type="button" class="size-btn" data-scale="xl" aria-pressed="false" aria-label="Extra large text size" title="Extra large text size">A++</button>
        </div>
        <div class="lang-toggle" id="langGroup" role="group" aria-label="Language">
          <button type="button" class="lang-btn" id="langEnBtn" data-lang="en" lang="en" aria-pressed="true">English</button>
          <button type="button" class="lang-btn" id="langTeBtn" data-lang="te" lang="te" aria-pressed="false">తెలుగు</button>
        </div>
        <button type="button" id="themeToggleBtn" class="theme-toggle-btn" aria-pressed="false">
          <svg class="icon-moon" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/></svg>
          <svg class="icon-sun" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41"/></svg>
        </button>
        <button type="button" id="savedChip" class="saved-toggle-btn" aria-pressed="false"></button>
      </div>
    </div>
    <div class="container">
      <details class="intro-card" id="introCard">
        <summary class="intro-summary-line">
          <span id="introSummaryLine"></span>
          <svg class="intro-chevron" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><polyline points="6 9 12 15 18 9"></polyline></svg>
        </summary>
        <div class="intro-body">
          <p id="introSummary"></p>
          <p id="introSource" class="intro-source"></p>
        </div>
      </details>
    </div>
  </header>

  <search class="controls-bar">
    <div class="container">
      <div class="controls-grid">
        <div class="search-wrap">
          <label for="searchInput" id="searchLabel" class="visually-hidden">Search books</label>
          <svg class="search-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
            <circle cx="11" cy="11" r="8"></circle>
            <line x1="21" y1="21" x2="16.65" y2="16.65"></line>
          </svg>
          <input
            type="search"
            id="searchInput"
            class="search-input"
            autocomplete="off"
            spellcheck="false"
            placeholder="Search title, author, topic, or catalog #..."
          >
          <button type="button" id="clearSearchBtn" class="clear-search" aria-label="Clear search">&times;</button>
        </div>

        <button type="button" id="filtersToggleBtn" class="filters-toggle-btn" aria-expanded="false" aria-controls="filtersPanel">
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><line x1="4" y1="6" x2="20" y2="6"></line><line x1="4" y1="12" x2="20" y2="12"></line><line x1="4" y1="18" x2="20" y2="18"></line><circle cx="9" cy="6" r="2" fill="currentColor" stroke="none"></circle><circle cx="16" cy="12" r="2" fill="currentColor" stroke="none"></circle><circle cx="11" cy="18" r="2" fill="currentColor" stroke="none"></circle></svg>
          <span id="filtersToggleLabel"></span>
          <span id="filtersActiveBadge" class="filters-active-badge" hidden>0</span>
        </button>

        <button type="button" id="confirmedOpenChip" class="confirmed-open-chip" aria-pressed="false"></button>

        <button type="button" id="resetFiltersBtn" class="reset-filters-btn"></button>
      </div>

      <div id="filtersPanel" class="filters-panel" hidden>
        <div class="chips-row">
          <div id="formatChips" class="chip-group" role="group" aria-label="Browse by format"></div>
        </div>
        <div class="chips-row">
          <div id="eraChips" class="chip-group" role="group" aria-label="Browse by era"></div>
        </div>
      </div>
    </div>
  </search>

  <main>
    <div class="container">
      <div id="homeSection" class="home-section" hidden>
        <div id="homeSelector" class="home-selector" role="group" aria-label="Spotlight and collections"></div>

        <div id="spotlightSection" class="spotlight-section">
          <p id="spotlightSub" class="spotlight-sub"></p>
          <div id="spotlightGrid" class="books-grid spotlight-grid"></div>
        </div>

        <div id="collectionsSection" class="collections-showcase" hidden>
          <div id="subChips" class="sub-chips" role="group" aria-label="Sub-categories" hidden></div>
          <div id="categoryNote" class="category-note" hidden></div>
        </div>
      </div>

      <div id="mainGridSection">
        <h2 id="booksHeading" class="visually-hidden" tabindex="-1">Book Catalog Results</h2>
        <div class="results-meta">
          <div id="resultsCount" class="results-count" aria-live="polite"></div>
          <div>
            <label for="sortSelect" id="sortLabel" class="visually-hidden">Sort books</label>
            <select id="sortSelect" class="control-select results-sort"></select>
          </div>
        </div>

        <div id="booksGrid" class="books-grid"></div>
        <div id="emptyState" class="empty-state" hidden>
          <h2 id="emptyTitle">No matching books found</h2>
          <p id="emptyHint">Try a shorter keyword, switch between Telugu and English spelling, or clear the category filter.</p>
        </div>

        <div id="loadMoreWrap" class="load-more-wrap" hidden>
          <button type="button" id="loadMoreBtn" class="btn-load-more"></button>
        </div>
      </div>
    </div>
  </main>

  <dialog id="previewDialog" class="preview-modal" closedby="any" aria-labelledby="previewTitle">
    <div class="modal-header">
      <div class="modal-title-group">
        <h1 id="previewTitle">Book Preview</h1>
        <div id="previewMeta" class="modal-subtitle"></div>
        <div id="previewBadges" class="card-badges" hidden></div>
        <p id="previewDesc" class="modal-desc" hidden></p>
      </div>
      <div class="modal-actions">
        <button type="button" id="modalBookmarkBtn" class="btn-modal-action btn-bookmark" aria-pressed="false"></button>
        <button type="button" id="modalShareBtn" class="btn-modal-action"></button>
        <a id="modalDriveLink" class="btn-drive" href="#" target="_blank" rel="noopener noreferrer"></a>
        <form method="dialog" class="modal-close-form">
          <button type="submit" id="modalCloseBtn" class="btn-modal-close" autofocus aria-label="Close preview">&times;</button>
        </form>
      </div>
    </div>
    <div class="modal-body">
      <div id="previewLoading" class="preview-loading">
        <div id="previewSpinner" class="spinner" aria-hidden="true"></div>
        <span id="previewLoadingText">Loading book preview from Google Drive...</span>
        <p id="previewSlowHint" class="preview-slow-hint" hidden></p>
        <p id="previewExternalHint" class="preview-slow-hint" hidden></p>
      </div>
      <iframe
        id="previewIframe"
        class="preview-iframe"
        title="Book PDF Preview"
        allow="autoplay"
        referrerpolicy="no-referrer"
      ></iframe>
      <div id="previewMedia" class="preview-media" hidden></div>
    </div>
    <div class="modal-footer">
      <span id="modalHint">Reading inside your browser — no download needed.</span>
      <a id="modalFooterDriveLink" href="#" target="_blank" rel="noopener noreferrer"></a>
      <div id="modalAltSources" class="modal-alt-sources" hidden>
        <span id="modalAltSourcesLabel" class="modal-alt-sources-label"></span>
      </div>
    </div>
  </dialog>

  <footer class="site-footer">
    <div class="container footer-inner">
      <p id="footerCreator" class="footer-creator"></p>
      <p id="footerSources"></p>
      <p id="footerDisclaimer" class="footer-disclaimer"></p>
    </div>
  </footer>

  <button type="button" id="backToTopBtn" class="back-to-top" aria-label="Back to top" title="Back to top">
    <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
      <polyline points="18 15 12 9 6 15"></polyline>
    </svg>
  </button>

  <div id="toast" class="toast" role="status" aria-live="polite"></div>

  <script id="catalog-data" type="application/json">__CATALOG_JSON__</script>
  <script id="featured-data" type="application/json">__FEATURED_JSON__</script>
  <script>
    (() => {
      const DATA = JSON.parse(document.getElementById('catalog-data').textContent);
      // Named "Spotlight" (not "Featured") to avoid colliding with the unrelated
      // pre-existing "Sort: Featured" default-ordering mode below.
      const SPOTLIGHT_RAW = JSON.parse(document.getElementById('featured-data').textContent || '{"entries":[],"calendar_themes":[],"editors_picks":[]}');
      const CATEGORIES = DATA.categories;
      const DESCRIPTIONS = DATA.descriptions || {};
      const REAL_COVERS = DATA.covers || {};
      const PAGE_SIZE = 60;

      function formatEnglishTitle(str) {
        return str
          .replace(/([a-z])([A-Z])/g, '$1 $2')
          .replace(/([A-Z]+)([A-Z][a-z])/g, '$1 $2')
          .replace(/([A-Za-z])(\d)/g, '$1 $2')
          .replace(/(\d)([A-Za-z])/g, '$1 $2')
          .replace(/\s*[-_]+\s*/g, ' – ')
          .replace(/\s+/g, ' ')
          .trim();
      }

      function extractAuthorQuery(authorStr) {
        // Use primary author name before parenthetical translator/commentator notes for broader discovery
        const base = authorStr.replace(/\s*\([^)]*\)\s*/g, ' ').split(/[,;]/)[0].trim();
        return base.length >= 3 ? base : authorStr.trim();
      }

      // Precompute normalized search strings for instant, forgiving Telugu + English matching
      const BOOKS = DATA.books.map((row) => {
        const [no, catIdx, te, en, pages, sizeMb, driveId, sourceType, externalUrl, sourceLabel, contentFormatRaw, mediaUrl, dateAdded, altSourcesRaw] = row;
        const contentFormat = contentFormatRaw || 'book';
        const cat = CATEGORIES[catIdx];
        const meta = DESCRIPTIONS[String(no)] || null;
        const authorEn = meta ? meta[0] : '';
        const authorTe = meta ? meta[1] : '';
        const year = meta && meta[2] != null ? String(meta[2]) : '';
        const descEn = meta ? meta[3] : '';
        const descTe = meta ? meta[4] : '';
        const publisherEn = meta && meta[5] ? meta[5] : '';
        const rightsStatus = meta && meta[6] ? meta[6] : '';
        const provenanceOrigin = meta && meta[7] ? meta[7] : '';
        const humanReviewed = meta && meta[8] ? meta[8] : '';
        const yearMatch = year.match(/\b(1[89]\d{2}|20[0-2]\d)\b/);
        const yearNum = yearMatch ? Number(yearMatch[1]) : 0;
        const enDisplay = formatEnglishTitle(en);
        const enSpaced = enDisplay.toLowerCase();
        const enCompact = en.replace(/[^a-zA-Z0-9]/g, '').toLowerCase();
        const searchBlob = `${no} ${te.toLowerCase()} ${en.toLowerCase()} ${enSpaced} ${enCompact} ${cat.te.toLowerCase()} ${cat.en.toLowerCase()} ${authorEn.toLowerCase()} ${authorTe.toLowerCase()} ${publisherEn.toLowerCase()} ${descEn.toLowerCase()} ${descTe.toLowerCase()} ${year} ${(sourceLabel || '').toLowerCase()}`;
        return {
          no,
          catIdx,
          te,
          en,
          enDisplay,
          pages,
          sizeMb,
          driveId,
          sourceType: sourceType || 'drive',
          externalUrl: externalUrl || '',
          sourceLabel: sourceLabel || '',
          contentFormat,
          mediaUrl: mediaUrl || '',
          dateAdded: dateAdded || '',
          altSources: (altSourcesRaw || []).map(([url, label]) => ({ url, label })),
          authorEn,
          authorTe,
          year,
          yearNum,
          publisherEn,
          descEn,
          descTe,
          rightsStatus,
          provenanceOrigin,
          humanReviewed,
          searchBlob,
        };
      });

      // Real rights_status values seen in the data (2027-01-01): link-only-unknown,
      // confirmed-open, restricted, link-only-presumed-in-copyright, and
      // link-only-in-copyright. Only "confirmed-open" gets the green pill; the two
      // rare in-copyright variants render as "Restricted" (same as "restricted"
      // itself) since all three mean "known not to be freely licensed," as opposed
      // to link-only-unknown's "we just don't know."
      function rightsPillKind(rightsStatus) {
        if (rightsStatus === 'confirmed-open') return 'open';
        if (rightsStatus === 'link-only-unknown') return 'link-only';
        if (rightsStatus) return 'restricted';
        return null;
      }
      // provenance.human_reviewed is free text in this data ("none", or a string
      // describing a partial review), not a strict "verified" enum -- any non-
      // "none" value counts as human-reviewed.
      function provPillKind(book) {
        if (book.humanReviewed && book.humanReviewed !== 'none') return 'human';
        if (book.provenanceOrigin === 'source_human_metadata') return 'source-api';
        if (book.provenanceOrigin === 'ai_generated') return 'ai';
        return null;
      }
      const CONFIRMED_OPEN_COUNT = BOOKS.filter((b) => b.rightsStatus === 'confirmed-open').length;

      // "Spotlight" is a thin curatorial overlay (library staff-picks model) — it
      // never removes or filters anything, it just flags specific existing
      // catalog_no entries for extra prominence (homepage spotlight + a filter chip).
      const SPOTLIGHT_BY_NO = new Map(SPOTLIGHT_RAW.entries.map((e) => [e.catalog_no, e]));
      const EDITORS_PICKS_BY_NO = new Map((SPOTLIGHT_RAW.editors_picks || []).map((e) => [e.catalog_no, e]));
      BOOKS.forEach((b) => {
        b.spotlighted = SPOTLIGHT_BY_NO.has(b.no) || EDITORS_PICKS_BY_NO.has(b.no);
      });

      function getSpotlightBlurb(book, lang, map = SPOTLIGHT_BY_NO) {
        const se = map.get(book.no);
        if (!se) return '';
        return lang === 'te' ? se.blurb_te : se.blurb_en;
      }

      // "What's New" — recency by original publication, not by date_added (that's a
      // separate, already-existing "New Arrivals" fallback). Essays get true month
      // precision from eemaata's own /issues/YYYYMM/ URL convention; books mostly only
      // carry a bare year, so "a few months" degrades to "this calendar year" for them
      // rather than claiming false precision.
      const NOW = new Date();
      const CUR_YM = NOW.getFullYear() * 12 + NOW.getMonth();
      function issueYm(url) {
        const m = /\/(\d{4})(\d{2})\//.exec(url || '');
        if (!m) return null;
        const y = Number(m[1]), mo = Number(m[2]);
        if (y < 1990 || y > NOW.getFullYear() + 1 || mo < 1 || mo > 12) return null;
        return y * 12 + (mo - 1);
      }
      function getWhatsNewPool() {
        const essays = BOOKS.filter((b) => {
          if (b.contentFormat !== 'essay') return false;
          const ym = issueYm(b.externalUrl);
          return ym != null && CUR_YM - ym <= 1 && CUR_YM - ym >= 0;
        });
        const booksRecent = BOOKS.filter((b) => {
          if (b.contentFormat !== 'book') return false;
          return b.yearNum && b.yearNum === NOW.getFullYear();
        });
        const combined = [...essays, ...booksRecent].sort((a, b) => {
          const ka = issueYm(a.externalUrl) ?? (a.yearNum * 12);
          const kb = issueYm(b.externalUrl) ?? (b.yearNum * 12);
          return kb - ka;
        });
        return {
          kind: 'whats_new',
          entries: combined.slice(0, 24).map((b) => ({ catalog_no: b.no, blurb_en: '', blurb_te: '', date_trigger: null })),
        };
      }
      function whatsNewReason(book, lang) {
        const ym = issueYm(book.externalUrl);
        const MONTHS_EN = ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
        if (ym != null) {
          const y = Math.floor(ym / 12), mo = ym % 12;
          return lang === 'te' ? `${y}-${String(mo + 1).padStart(2, '0')} సంచిక` : `${MONTHS_EN[mo]} ${y} issue`;
        }
        return lang === 'te' ? `${book.year} ప్రచురణ` : `Published ${book.year}`;
      }

      // Resolve today's spotlight pool, highest priority first: (1) a calendar_theme
      // (a multi-item occasion spotlight — health/science/education/civic/religious
      // observance — keyed by MM-DD and optionally a specific year for one-off events
      // like an eclipse), (2) a date-triggered single-work entry (a person's birth/death
      // anniversary), (3) the full curated pool, (4) the most recently added external
      // items ("New Arrivals") so the section is never blank. All date matching is on
      // the visitor's own local clock.
      function getTodaysSpotlightPool() {
        const today = new Date();
        const month = today.getMonth() + 1;
        const day = today.getDate();
        const year = today.getFullYear();
        const theme = (SPOTLIGHT_RAW.calendar_themes || []).find(
          (t) => t.month === month && t.day === day && (t.year == null || t.year === year)
        );
        if (theme) {
          return {
            kind: 'calendar_theme',
            theme,
            entries: theme.catalog_nos.map((no) => ({ catalog_no: no, blurb_en: '', blurb_te: '', date_trigger: null })),
          };
        }
        const dateMatches = SPOTLIGHT_RAW.entries.filter(
          (e) => e.date_trigger && e.date_trigger.month === month && e.date_trigger.day === day
        );
        if (dateMatches.length) return { kind: 'date', entries: dateMatches };
        if (SPOTLIGHT_RAW.entries.length) return { kind: 'curated', entries: SPOTLIGHT_RAW.entries };
        const newArrivals = BOOKS.filter((b) => b.sourceType === 'external')
          .slice()
          .sort((a, b) => b.no - a.no)
          .slice(0, 8)
          .map((b) => ({ catalog_no: b.no, blurb_en: '', blurb_te: '', date_trigger: null }));
        return { kind: 'new_arrivals', entries: newArrivals };
      }

      const FORMAT_INFO = {
        book: { icon: '📖', en: 'Books', te: 'పుస్తకాలు', matches: (f) => f === 'book' },
        essay: { icon: '📄', en: 'Essays & Articles', te: 'వ్యాసాలు', matches: (f) => f === 'essay' },
        audio: { icon: '🎵', en: 'Music & Audio', te: 'సంగీతం & ఆడియో', matches: (f) => f === 'audio' },
        photo: { icon: '🖼️', en: 'Photo Gallery', te: 'చిత్ర మాలిక', matches: (f) => f === 'photo' },
      };
      const FORMAT_COUNTS = {
        book: BOOKS.filter((b) => b.contentFormat === 'book').length,
        essay: BOOKS.filter((b) => b.contentFormat === 'essay').length,
        audio: BOOKS.filter((b) => b.contentFormat === 'audio').length,
        photo: BOOKS.filter((b) => b.contentFormat === 'photo').length,
      };

      // Era is a lightweight orthogonal filter over descriptions[].year (already
      // parsed into yearNum above). Undated items (yearNum === 0) have no era and
      // only show under "All Eras" -- they're excluded from classic/mid/modern.
      const ERA_INFO = {
        classic: { en: 'Classical & Pre-1950', te: 'ప్రాచీన & 1950 ముందు', matches: (y) => y > 0 && y < 1950 },
        mid: { en: 'Mid-Century (1950\u201399)', te: '1950\u201399', matches: (y) => y >= 1950 && y < 2000 },
        modern: { en: 'Contemporary (2000+)', te: 'సమకాలీన (2000+)', matches: (y) => y >= 2000 },
      };
      const ERA_COUNTS = {
        classic: BOOKS.filter((b) => ERA_INFO.classic.matches(b.yearNum)).length,
        mid: BOOKS.filter((b) => ERA_INFO.mid.matches(b.yearNum)).length,
        modern: BOOKS.filter((b) => ERA_INFO.modern.matches(b.yearNum)).length,
      };

      // The homepage lead strip used to be three separate sub-tabs (Editor's
      // Picks / Classics / What's New) a visitor had to pick between before
      // seeing anything. Now it's one small, always-visible blended set --
      // nothing to switch between. A genuine calendar occasion for the
      // visitor's local date still takes over the whole strip, same as before.
      function hasTodayPick() {
        const today = getTodaysSpotlightPool();
        return today.kind === 'calendar_theme' || today.kind === 'date';
      }
      function getHighlightsPool() {
        const today = getTodaysSpotlightPool();
        if (today.kind === 'calendar_theme' || today.kind === 'date') return today;
        const seen = new Set();
        const combined = [];
        (SPOTLIGHT_RAW.editors_picks || []).forEach((e) => {
          if (seen.has(e.catalog_no)) return;
          seen.add(e.catalog_no);
          combined.push({ ...e, _src: 'editors_picks' });
        });
        (SPOTLIGHT_RAW.entries || []).forEach((e) => {
          if (seen.has(e.catalog_no)) return;
          seen.add(e.catalog_no);
          combined.push({ ...e, _src: 'curated' });
        });
        getWhatsNewPool().entries.forEach((e) => {
          if (seen.has(e.catalog_no) || combined.length >= 14) return;
          seen.add(e.catalog_no);
          combined.push({ ...e, _src: 'whats_new' });
        });
        if (combined.length) return { kind: 'blended', entries: combined };
        return today;
      }
      function renderSpotlightSection() {
        const t = STRINGS[state.lang];
        el.spotlightGrid.innerHTML = '';
        const pool = getHighlightsPool();
        const books = pool.entries
          .map((e) => ({ book: BOOK_BY_NO.get(e.catalog_no), src: e._src }))
          .filter((x) => x.book)
          .filter((x) => state.format === 'all' || FORMAT_INFO[state.format].matches(x.book.contentFormat));
        if (pool.kind === 'calendar_theme') {
          // The strip has no per-theme tab label anymore, so its specific theme
          // name has nowhere else to appear -- fold it into the caption.
          const title = state.lang === 'te' ? pool.theme.title_te : pool.theme.title_en;
          const blurb = state.lang === 'te' ? pool.theme.blurb_te : pool.theme.blurb_en;
          el.spotlightSub.textContent = `${title} — ${blurb}`;
        } else if (pool.kind === 'new_arrivals') {
          el.spotlightSub.textContent = state.lang === 'te' ? 'ఇటీవల చేర్చిన అంశాలు' : 'Recently added to the collection';
        } else {
          el.spotlightSub.textContent = t.spotlightSub;
        }
        if (books.length === 0) {
          const empty = document.createElement('p');
          empty.className = 'spotlight-empty';
          empty.textContent = t.spotlightEmptyFormat;
          el.spotlightGrid.appendChild(empty);
          return;
        }
        books.forEach(({ book: b, src }, i) => {
          // Every card in this section should visibly say why it's here --
          // a calendar_theme has no per-book blurb of its own, so fall back to
          // the theme's own title+blurb as the badge tooltip; curated/date/
          // editors_picks entries carry their own per-book blurb; what's-new
          // is computed from publication recency.
          let reason = '';
          if (pool.kind === 'calendar_theme') {
            const theme = pool.theme;
            const title = state.lang === 'te' ? theme.title_te : theme.title_en;
            const blurb = state.lang === 'te' ? theme.blurb_te : theme.blurb_en;
            reason = `${title} — ${blurb}`;
          } else if (pool.kind === 'date') {
            reason = getSpotlightBlurb(b, state.lang);
          } else if (src === 'editors_picks') {
            reason = getSpotlightBlurb(b, state.lang, EDITORS_PICKS_BY_NO);
          } else if (src === 'curated') {
            reason = getSpotlightBlurb(b, state.lang);
          } else if (src === 'whats_new') {
            reason = whatsNewReason(b, state.lang);
          }
          el.spotlightGrid.appendChild(createBookCard(b, i, { spotlightReason: reason }));
        });
      }

      // The verb/icon for the primary card action must match the content format —
      // "Read" and the book icon are wrong for an audio recording or a photograph.
      const ACTION_LABELS = {
        en: { book: 'Read Now', essay: 'Read Now', audio: 'Listen Now', photo: 'View Photo' },
        te: { book: 'చదవండి', essay: 'చదవండి', audio: 'వినండి', photo: 'చూడండి' },
      };
      const BOOK_ACTION_ICON = '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M2 3h6a4 4 0 0 1 4 4v14a3 3 0 0 0-3-3H2z"/><path d="M22 3h-6a4 4 0 0 0-4 4v14a3 3 0 0 1 3-3h7z"/></svg>';
      const AUDIO_ACTION_ICON = '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5"/><path d="M15.54 8.46a5 5 0 0 1 0 7.07"/></svg>';
      const PHOTO_ACTION_ICON = '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3" y="3" width="18" height="18" rx="2"/><circle cx="8.5" cy="8.5" r="1.5"/><path d="M21 15l-5-5L5 21"/></svg>';
      const ACTION_ICONS = { book: BOOK_ACTION_ICON, essay: BOOK_ACTION_ICON, audio: AUDIO_ACTION_ICON, photo: PHOTO_ACTION_ICON };
      const SOURCE_INFO = {
        'Free Gurukul': { en: 'Free Gurukul Education Foundation', te: 'ఉచిత గురుకుల విద్యా ఫౌండేషన్', url: 'https://www.freegurukul.org', icon: 'data:image/png;base64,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' },
        'Telugu Wikisource': { en: 'Telugu Wikisource', te: 'తెలుగు వికీసోర్స్', url: 'https://te.wikisource.org', icon: 'data:image/png;base64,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' },
        'Project Gutenberg': { en: 'Project Gutenberg', te: 'ప్రాజెక్ట్ గుటెన్‌బర్గ్', url: 'https://www.gutenberg.org', icon: 'data:image/png;base64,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' },
        'maganti.org': { en: 'maganti.org', te: 'మాగంటి.ఆర్గ్', url: 'http://www.maganti.org', icon: 'data:image/png;base64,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' },
        'Internet Archive (DLI)': { en: 'Internet Archive (Digital Library of India)', te: 'ఇంటర్నెట్ ఆర్కైవ్ (డిజిటల్ లైబ్రరీ ఆఫ్ ఇండియా)', url: 'https://archive.org/details/digitallibraryindia', icon: 'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAACAAAAAgCAYAAABzenr0AAAEsklEQVR42sWXu24USxCGv77szOzsGrMhNwmQLQTCAQROEK9ATgbBEiBEBPl5AoR4BRJICYgIsYSEkG1ZaA2JRWBkJIy1MOzcu09w1K0dewwGfM4pybJ2prr7r7+q/6oRZ8+etfymCSEAsPa3t0D/irOUEikl1lqMMRRFAUAQBP5dXdcYYw4HgJQSpRTGGOq6Jk1TkiRBKYXWmpMnTwKwublJWZZUVUUcx3S7XZRSKKWw1lLX9b4s7QvAWsu3b99I0xStNUEQMDc3x8LCApcuXWJxcZG5uTkANjY2WFlZ4c2bN7x//57RaMR4PCbLMrTW9Pt9Op1Oexp314AQgrIs6XQ6XLhwgYWFBRYXF7l8+TKnTp06EK3b29uMRiNev37N27dvWV1d5dOnTwRBsIeJBgAhBEVRcPfuXa5evcrx48cZDAYA5HlOWZaUZYm1Fillowhd3rXWdDodwjAkCAKSJOHLly8sLy9z//79PUzo3dEbY3j+/DkAaZpS17V/5/5+ZC5CY4wHGkURL1688L+ni3QPgKqqOHr0KPfu3eMw7dWrV5RlSbfb3Z8BhzDPc9bW1qiqil6vh1IKgKqqmEwmKKXo9/uNfCZJgjGm4V/XNd+/f0drTVmW/grvC8AYQxzHrKys8OTJE06fPs2DBw/Y2dnBGMOJEye4ffs2o9GIx48fE4Yh1lqKouDmzZvMz8/z8OFDPn/+jLWWY8eOcefOHdbX11leXqbX6+3RCNlGV1VV3Lp1i+FwyPz8PFprhBBcvHiR4XDIjRs3kFLS7XbpdrtIKRkOhwyHQ86dO+c14Pz58/65K96f6oC1FqUURVFQ1zVRFGGMwRjjlS7P88ZmUkrKsqSu60aUWmvvv1/x6v0U0KlZEAS+osMwRCnFzMyMVzlXN9Pq5/y11iil/LvWs9oYEEKgtfZRuIiCIGhov2NBKYWU/2zl6sJaSxzHrf4/BRCGoReMOI690ERR1OgRrnCjKGqAcwe5Z1EUHQyAEAJrrUfsDpuO1P2fptR1wukWvTul+9WA/JGa/Rcm+Z9NthVgnue+B5Rl6XuAG0DquqYsS79uegipqsrvtbsvHIgB144dAHeH3XN3iDvQSbcDNw04z3MAsiyjruv2+mgDYK1tHOYKbJoBx9ZuBhxwKSVZlnlQB2bA0Td9mAPgQKVp2tB0a62nvqoqz4ADU1VVA/APldAtTNPU59EJk8ulO1wI4ft7kiTe1wlTURTe/5dmQjfxusJL0xQpJdvb2x5MlmWEYehznKYpQggmkwlpmtLpdBiPxw2QbaYGg8Ffu+mPoogkSVhdXeXdu3eEYchgMEAIwcePH3n58iVfv35ldnaWmZkZjhw5ws7ODmtra6yvrzf8Nzc3WVpa4sOHD60sNGZCpRTj8ZgrV67w9OlTiqKg1+s1FrgBw0XvrCxL8jyn3++3+l+/fp2lpSVmZ2d9bbQOJGEYsrW1xaNHjxrF5Rdo7Wf9to+W3d8AbpbY2toiDMM9qfAMuHkwjmOePXvWGEb/xKb7yLVr15hMJj6IPSlwvf3MmTOtM/yffEMWRcHGxgbGmEZQou3jNMuyQ29IQgjfzn96Dd0gcdjWdhX1QR3/LfsbY/f3gPz4ufsAAAAASUVORK5CYII=' },
        'eemaata': { en: 'eemaata (ఈమాట)', te: 'ఈమాట', url: 'https://eemaata.com', icon: 'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAACAAAAAgCAYAAABzenr0AAAJoUlEQVR42oWWa4yexXXHf2dmnsu777vr9a5va3u5FOyaYGyI0og4LSWRQG2ThiAR4qBe1JY07YcqpI2ERFs1qipFKlJphWh6l0KTtkmBxNRCFCckKAZlk0ANxsZ2iC/Y7K693rX38t6eZ+acflgbxa6K5/PMmTP/c+Z/ftgVVtLaKqssqZqljrXrvkUzmz74TTv0pfdbb/aAqSWzumuVmukV4sXUN7Pa1JJVqTbHFZazQGY1opHaZZTecW7iX+l//dfJ3TzZyp+hmxxKwBOvFA4vOSk5UCFI4IoJ9F2kS8B8Bt02J/Y8SO/p36AsSsLpNguvPkXhIQGCXjGBpAYmCEZqzyNmZu92QKtEnXs4t48zT38OOfoirFiFs5rU6VE3N7LunkdojH+IZBnBXf4mw8wQEQwhqRKcMX38ILnzV1DAFJd50vxxjj99P9mJ7xIGViJJkJgIZc7Q2UMc3vUg/blJBMFML7k8RiVplzr1iBGCc8wcfQFnZxhefy3hXW7HxIH2mNnzl7gT+5HGWlxlDPglKuc5V3nYfh/X7/g0Yfgq1Ho4V1wSRSQiOoA4QUKPo4dfoiFNxjbdTEX+/ydwUbalqf2EN7/OUD5AJ0LLG7XzTKdRxj70u4zs+B0SI6gZXj1ymagiIE7Q2ObkkQmKVsmaNdvQVGDO3qUEZhjQO/0G0pul8iMESdRSMVt5xj78+7R2/CGpHoY6IbaAJQ8oXOgqNXAUmJ3h2ME9NMsmG8Y/QM8g0icjXaqAGRiGagVW41yLfr1AI3oWSYRQI4ttWtd/nNH3fZqeJiRkeARkCMsgWoWvPeYSPVcg/bOcfO27rLtqM8XYNpIJA2WJLOtzqQIihiNS+4y+BByJPBSoy2j4iElJn4zi+g9S+UEKrfEiyzojCIKvCvphHkJO2Zvl9b2Ps/KqLQyMbcclxYshLO8HLi+BYJqRVTV5EsDTWrud+XItWWzjtEQFvL9gILb8xd7RXJTkzhHcKP3uLC8890XGNl7H6NgNVMlwMb2z9R2j++mmU4PojN7U95ic+Gf6dGDj+wlXb6dqnyeTARpZzeLB57H2WSxrISIogpoRU6TOhqA9w3NPfopV697DxhvuoupVFKlG8RfU+qkEKjNQRU2JpqBC3TuLPf8A09/4LMweZcNHH2V+/H2khSM0pEF54lmmvvoJpn/4GEvnD2DWBRGCz2nPHee/vvQrrMg3ctOtv42mJXKf4X3A5/J/el0qjeZxiClJHFbNMfWVTxJmXsH3I/Nlg+L2L7Dhml9mav+jxAPPMHD+LbKqQ3TQG7maYu12ss130Bu5lh/t/Vsauobb7nsYy4aQ2hEyBalwmiMuvzSBpLUhAVKF88aZvX+N7vkTdHAVjaU2vZVbqD+8k1Wb7icrh6jn32LxrQmqY9+mOvVDBs4cQWSJoykwM3ILa9ZtZ7hZsW7bTsqhn6cxPEgFYIncPPjLFEipZzU5hRPm3tzL3BM7GXGLtPtCGt/B2K/+DWF0EzHN4wScNVCf4zCq9lnS/ASHv/13nJs5ia3fhp16iRvbR3F+lHp0M/7nPsWGm+8jhlFEO3hXXmg9wxCcMyGJ0WvPs/CdzzOsXTraJKy9kdGP/T1+dBNSRwoZxMkKkkGo22hvkbK5mplqLce6hjZHeev4HtZzntGwmjpEivOvI7sf5OhX7iZOv466BinVkMC0i6rh+h5KHHMTf4GffpUknhACwx/5IgMj44QUkeAxERyKw+jKAFk5xLEDu3jpqc9B/xQvn/gOt975BdbccC9ne/P4LMd8k7IYJRyb4Oiuu0jTr6KuYBkHHI6Ig0A1e5jqR19mKOR0+0s0brobt+E26ipxedHMhEYQDv7Pv/HCrodwcpIDx49y3Xvv4sb3fobGz34EmjlBA5GaOp9hdbGB1um3mfzWH+Hr0yigJqSouBzH9JF/p1iap/JNfC6kLfeQaSKTNkmWJyMGqoLPcn78g8d5+Zk/w/sZDs3NsnLTjdx5x6N0osDoJjQvlgdByrG4krnsFGW+lvDma8wefp4gEQxEBLekC2SH9lIXzWX08i2KgRbOOdCc2irqWtEavDcOvfxVJp59hDrN8WanTTl0LTvveZjhoXGCU7Sq8f2A+JrSapwmgg2i0id3HeqfPE9PAyIe8Q6XL51GFqbIPEQzonZhaQlFsNwoaoCAKxJH9j3Ovmcfop1N85N+ojl0Hfff+y+sGf0FulUid0I6uAvpzRNEUOdAEiSPAM4pOneM3CpMlp3Xud4Cqb+AF0W9w9c9OicmAKjU6GRCnhunXnuSV596mNn5Lic704zfcCuf+a0nGb16K4taUxZw7sh/c37inwjlALFWcIKqgNiFSSOkqoNqhWEkcYTK59Q+EFTxZpS0WHrjKQZ33IvPrkJSj6l9X+O5J/6UGfc2jffcwj3bHmH71ruo8waGp5FOM/fSP7L44qMM6QLdbC157CAaccGhyXDekdSQ5jDqSzBFxQiuaOKzYXycIlUFvjGEm3uFmd1/zPpf+iukXA2Nce74zcdorr+GkeZmBEgR+gunWXhjN53X/wN5+0UGXY7lQ2Sps/xqMdQqzAZROtROKFbfDC4QYhcwghu4msbqW4hv7CNvjaLVOUa1YH7/s5ycPc7ALTtZee0HcOU10G7TOfMMS6cPwskf0Dv1GvnCcQa1wDVWsugiISXchYmXFCzLybXGUo/Kr2DF1jvRCyjiAOlptOrQbib/89cYaQjRtXC9jOAT/ThFo4JeuYa2RErXRlNBXfXIA2QhkLIWUhVkFhG3eAGy3EWsxUKgEROT/ciqX3yANbc/RLSAU8M5Q+pe22JWMLv794gvf5lWY5CUgUbILKd2jlB1EG+0nVAYeAmID1RVQlzCQo2px6cWQsJctezzZGS06XQTdvPHWfnRx8jdIJlVJCkRlxCrK+uGjKI9yeQ3HsAOPUExOEJSjxeIGE4Mh5HMLpIUDgMzcgUTwSygBNTrMvRYhfTn6UiD8oOfZez2z5NYgXPLBnQxkCSLpjESpCB2zzP7wp9z/pWvMajTZGULBAyHkoF4RBVQLpJdMsG7hFBjJFQM63To0yQb30Hrtj9g8Po76KaSAQznL4US6atZTgcj0BYI5MQff5P57/8D/ZP7cf023mpylyiCQ50QU0IA7x2i0ItGNI+FEhsYozW+lWzLx2htuRvJc6IaokpAwYdLsEyS1YaBJA9URPEkH1CL2OT36U/upzp/jGr2IK47jetUxBgRgRAC2hxCG2MUq2+itXozxcatxKGtmINcDUsR7wU1qMVTuEux7H8B3ug29LGd7lcAAAAASUVORK5CYII=' },
        'Vanguri Foundation': { en: 'Vanguri Foundation', te: 'వంగూరి ఫౌండేషన్', url: 'https://www.vangurifoundation.org', icon: 'data:image/png;base64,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' },
        'koumudi.net': { en: 'koumudi.net', te: 'కౌముది', url: 'https://www.koumudi.net', icon: 'data:image/png;base64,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' },
        'StoryWeaver': { en: 'StoryWeaver (Pratham Books)', te: 'స్టోరీవీవర్ (ప్రథమ్ బుక్స్)', url: 'https://storyweaver.org.in', icon: 'data:image/png;base64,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' },
        'Bloom Library': { en: 'Bloom Library', te: 'బ్లూమ్ లైబ్రరీ', url: 'https://bloomlibrary.org' },
        'Library of Congress': { en: 'Library of Congress', te: 'లైబ్రరీ ఆఫ్ కాంగ్రెస్', url: 'https://www.loc.gov/books/?q=telugu' },
        'Internet Archive (Bharati)': { en: 'Internet Archive (Bharati)', te: 'ఇంటర్నెట్ ఆర్కైవ్ (భారతి)', url: 'https://archive.org/search?query=Bharati+Telugu' },
        'Internet Archive (Pre-1924)': { en: 'Internet Archive (Pre-1924)', te: 'ఇంటర్నెట్ ఆర్కైవ్ (1924కు ముందు)', url: 'https://archive.org/search?query=telugu' },
        'Vihanga': { en: 'Vihanga', te: 'విహంగ', url: 'https://www.vihanga.com/' },
        'Saaranga': { en: 'Saaranga', te: 'సారంగ', url: 'https://saaranga.app/' },
        'Endangered Archives Programme (EAP038)': { en: 'Endangered Archives Programme (British Library)', te: 'ఎండేంజర్డ్ ఆర్కైవ్స్ ప్రోగ్రామ్ (బ్రిటిష్ లైబ్రరీ)', url: 'https://eap.bl.uk/' },
        'andhrabharati.com': { en: 'andhrabharati.com', te: 'ఆంధ్రభారతి', url: 'https://andhrabharati.com' },
        'telugubhagavatam.org': { en: 'telugubhagavatam.org', te: 'తెలుగుభాగవతం.org', url: 'https://telugubhagavatam.org' },
        'teluguramayanah.com': { en: 'teluguramayanah.com', te: 'తెలుగురామాయణం.com', url: 'https://teluguramayanah.com' },
        'ebooks.tirumala.org': { en: 'TTD ePublications', te: 'టిటిడి ఇ-పబ్లికేషన్స్', url: 'https://ebooks.tirumala.org' },
        'kathanilayam.com': { en: 'Katha Nilayam', te: 'కథానిలయం', url: 'https://kathanilayam.com' },
        'sanchika.com': { en: 'Sanchika', te: 'సంచిక', url: 'https://sanchika.com' },
      };

      function sourceIconHtml(label) {
        const info = SOURCE_INFO[label];
        if (info && info.icon) {
          return `<img src="${info.icon}" alt="" width="14" height="14" class="source-icon">`;
        }
        return '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true" class="source-icon-fallback"><circle cx="12" cy="12" r="10"/><path d="M2 12h20M12 2a15 15 0 0 1 0 20M12 2a15 15 0 0 0 0 20"/></svg>';
      }
      function escAttr(s) {
        return String(s).replace(/&/g, '&amp;').replace(/"/g, '&quot;');
      }
      // Compact, truncating pill for card footers -- keeps every source's badge the
      // same shape regardless of how long its full name is (e.g. "Free Gurukul").
      function sourceBadgeHtml(label) {
        const info = SOURCE_INFO[label];
        const fullName = info ? info[state.lang] || info.en : label;
        return `<span class="stat-item stat-source" title="${escAttr(fullName)}">${sourceIconHtml(label)}<span class="stat-source-label">${label}</span></span>`;
      }
      // Rights/provenance pills, shared by the card grid and the preview modal.
      // Free Gurukul's own native catalog has neither field -- rightsPillKind/
      // provPillKind both return null for it, so no badge renders rather than
      // fabricating one from data that doesn't exist.
      function rightsProvBadgesHtml(book) {
        const t = STRINGS[state.lang];
        const rKind = rightsPillKind(book.rightsStatus);
        const pKind = provPillKind(book);
        const parts = [];
        if (rKind) parts.push(`<span class="rights-pill rights-pill--${rKind}">${t.rightsPillLabel[rKind]}</span>`);
        if (pKind) parts.push(`<span class="prov-pill prov-pill--${pKind}">${t.provPillLabel[pKind]}</span>`);
        return parts.join('');
      }
      // One-click "Ask ChatGPT" deep link (https://chatgpt.com/?q=) -- prefills a
      // bilingual question grounded in our own title/author/description, with a
      // link to the source, so it works even when ChatGPT can't fetch/read a
      // scanned PDF itself. ChatGPT's own account/quota is used, not ours.
      // Tested against ChatGPT, Claude and Gemini deep links: ChatGPT's ?q= was the
      // only one that was both reliable and fast (Claude's worked but took over a
      // minute; Gemini's community-reported ?prompt= didn't take at all).
      function bookReadUrl(book) {
        return book.sourceType === 'external' ? book.externalUrl : `https://drive.google.com/file/d/${book.driveId}/view`;
      }
      function askAiUrl(book) {
        const title = book.te;
        const titleEn = book.enDisplay;
        const author = state.lang === 'te' ? (book.authorTe || book.authorEn) : (book.authorEn || book.authorTe);
        const year = book.year || '';
        const desc = state.lang === 'te' ? (book.descTe || book.descEn) : (book.descEn || book.descTe);
        const url = bookReadUrl(book);
        const prompt = state.lang === 'te'
          ? `నేను ఈ తెలుగు రచన గురించి చూస్తున్నాను: "${title}" (${titleEn})` +
            (author ? `, రచయిత: ${author}` : '') + (year ? `, ${year}` : '') + `.\n` +
            (desc ? `క్లుప్త వివరణ: ${desc}\n` : '') +
            `ఇక్కడ చూడవచ్చు: ${url}\n` +
            `ఈ రచన గురించి సాహిత్య/చారిత్రక దృక్కోణం ఇవ్వగలరా, మరియు నేను అడగగల కొన్ని తదుపరి ప్రశ్నలను సూచించగలరా?`
          : `I'm looking at this Telugu work: "${title}" (${titleEn})` +
            (author ? `, by ${author}` : '') + (year ? `, ${year}` : '') + `.\n` +
            (desc ? `Short description: ${desc}\n` : '') +
            `You can view it here: ${url}\n` +
            `Can you give me some literary/historical perspective on this work, and suggest a few follow-up questions I could ask?`;
        return `https://chatgpt.com/?q=${encodeURIComponent(prompt)}`;
      }
      const EXTERNAL_SOURCE_LABELS = Array.from(
        new Set(BOOKS.filter((b) => b.sourceType === 'external').map((b) => b.sourceLabel).filter(Boolean))
      );
      const SOURCE_COUNTS = new Map(
        ['Free Gurukul', ...EXTERNAL_SOURCE_LABELS].map((label) => [
          label,
          label === 'Free Gurukul'
            ? BOOKS.filter((b) => b.sourceType !== 'external').length
            : BOOKS.filter((b) => b.sourceLabel === label).length,
        ])
      );
      // One ordered list, largest contributor first — shared by the intro paragraph
      // and the footer, so no single source reads as more important than the rest.
      const ALL_SOURCE_LABELS_BY_CONTRIBUTION = ['Free Gurukul', ...EXTERNAL_SOURCE_LABELS].sort(
        (a, b) => SOURCE_COUNTS.get(b) - SOURCE_COUNTS.get(a)
      );
      // Only name a source in the prominent intro paragraph once it has a meaningful
      // number of items — a 2-book pilot addition doesn't deserve top billing yet,
      // but the footer (small print) still lists every external source regardless.
      const INTRO_CREDIT_THRESHOLD = 10;
      const CREDITED_SOURCE_LABELS = ALL_SOURCE_LABELS_BY_CONTRIBUTION.filter(
        (label) => label !== 'Free Gurukul' && SOURCE_COUNTS.get(label) >= INTRO_CREDIT_THRESHOLD
      );

      // Joins format parts "a, b & c" style, Oxford-comma-free, dropping any
      // format whose count is 0 (e.g. "photo sets" before any photo archives exist).
      function joinFormatParts(parts) {
        if (parts.length === 0) return '';
        if (parts.length === 1) return parts[0];
        return parts.slice(0, -1).join(', ') + ' & ' + parts[parts.length - 1];
      }

      const STRINGS = {
        en: {
          pageTitle: 'Telugu Literary Commons — తెలుగు సాహిత్య సంపద',
          siteTitle: 'Telugu Literary Commons',
          siteSubtitle: (total, archives) =>
            `తెలుగు సాహిత్య సంపద · ${total.toLocaleString()} works across ${archives.toLocaleString()} public archives`,
          introSummaryLine: (c, cats) => `${joinFormatParts([
            c.book ? `${c.book.toLocaleString()} free Telugu books` : null,
            c.essay ? `${c.essay.toLocaleString()} essays & articles` : null,
            c.audio ? `${c.audio.toLocaleString()} recordings` : null,
            c.photo ? `${c.photo.toLocaleString()} photo sets` : null,
          ].filter(Boolean))} across ${cats} categories — search, read, listen & view instantly in your browser`,
          introSummary: () =>
            `Every format, across every genre — epics &amp; scriptures (Ramayana, Mahabharata, Bhagavad Gita, Bhagavatam, Vedas, Upanishads, Puranas), yoga &amp; philosophy, classic poetry (Shatakalu, Kavyalu), biographies, history, science, children's books, and social awareness.`,
          introSource: (labels) => {
            const extra = labels
              .map((l) => {
                const info = SOURCE_INFO[l];
                return info ? `<a href="${info.url}" target="_blank" rel="noopener noreferrer">${info.en}</a>` : l;
              })
              .join(', ');
            return `Content is curated from multiple free, publicly-available sources, including the <em>3500 Free Telugu Books (V5.0)</em> catalog from <a href="https://www.freegurukul.org" target="_blank" rel="noopener noreferrer">Free Gurukul Education Foundation</a>${extra ? `, and ${extra}` : ''}.`;
          },
          skipToBooks: 'Skip to results',
          homeLinkAria: 'Telugu Literary Commons — Home (reset all filters)',
          booksHeading: 'Catalog Results',
          textSizeLabel: 'Text size',
          searchLabel: 'Search by title, author, publisher, or topic',
          sortLabel: 'Sort results',
          subCatsLabel: 'Sub-categories',
          searchPlaceholder: 'Search title, author, publisher, or topic...',
          allFormats: 'All Formats',
          formatEssay: 'Essay',
          formatAudio: 'Audio',
          formatPhoto: 'Photo',
          allEras: 'All Eras',
          savedChip: (n) => `Saved (${n})`,
          confirmedOpenChip: (n) => `✓ Confirmed Open (${n.toLocaleString()})`,
          confirmedOpenChipTitle: 'Show only works with a confirmed open license',
          themeToggleToLight: 'Switch to light theme',
          themeToggleToDark: 'Switch to dark theme',
          rightsPillLabel: { open: '✓ Confirmed Open', 'link-only': 'Link-Only', restricted: 'Restricted' },
          provPillLabel: { human: '★ Human Verified', 'source-api': 'Source API', ai: 'AI-Assisted' },
          spotlightSub: 'A hand-picked look at notable works and creators in the collection',
          spotlightBadgeAria: 'Spotlighted pick',
          spotlightEmptyFormat: 'No spotlighted works in this format right now — try "All Formats".',
          spotlightHeading: 'Spotlight',
          allInGroup: (name, n) => `All ${name} (${n})`,
          moreDesc: 'More',
          lessDesc: 'Less',
          filterByAuthor: (a) => `${a} — filter by this creator`,
          authorPrefix: 'by',
          driveAria: (title) => `Drive: ${title} (opens in new tab)`,
          readAria: (title, fmt) => `${ACTION_LABELS.en[fmt] || ACTION_LABELS.en.book}: ${title}`,
          previewIframeTitle: (title) => `PDF preview of ${title}`,
          saveBook: 'Save for Later',
          savedBook: 'Saved for Later',
          saveShort: 'Save',
          savedShort: 'Saved',
          copyLink: 'Copy Link',
          copyLinkTitle: 'Copy direct link to this item',
          askAiLabel: 'Ask ChatGPT',
          askAiTitle: (title) => `Ask ChatGPT about "${title}" (opens ChatGPT in a new tab, using your own account)`,
          copiedShort: 'Copied!',
          toastCopied: (title) => `Link copied for "${title}"`,
          toastSaved: (title) => `Saved "${title}"`,
          toastRemoved: (title) => `Removed "${title}" from your saved items`,
          toastAuthorFilter: (a) => `Showing results matching "${a}"`,
          toastOpeningExternal: (label) => `Opening on ${label}…`,
          emptySavedTitle: 'Nothing saved yet',
          emptySavedHint: 'Click the bookmark icon on any item to save it here for later.',
          backToTop: 'Back to top',
          sortOptions: {
            featured: 'Sort: Featured',
            'title-asc': 'Sort: Title (A → Z)',
            'author-asc': 'Sort: Author (A → Z)',
            'year-desc': 'Sort: Year (Newest first)',
            'year-asc': 'Sort: Year (Oldest first)',
          },
          showingCount: (shown, filtered, total) =>
            filtered === total
              ? `Showing <strong>${shown.toLocaleString()}</strong> of <strong>${total.toLocaleString()}</strong> items`
              : `Showing <strong>${shown.toLocaleString()}</strong> of <strong>${filtered.toLocaleString()}</strong> matching items (${total.toLocaleString()} total)`,
          resetFilters: 'Reset filters',
          filtersLabel: 'Filters',
          pagesLabel: (p) => `${p.toLocaleString()} pages`,
          sizeLabel: (s) => `${s} MB`,
          readBtn: (fmt) => ACTION_LABELS.en[fmt] || ACTION_LABELS.en.book,
          driveBtn: 'Drive',
          openInDrive: 'Open in Drive ↗',
          openExternal: (label) => `Open on ${label} ↗`,
          loadMore: (rem) => `Load More (${rem.toLocaleString()} remaining)`,
          emptyTitle: 'No matching results found',
          emptyHint: 'Try a shorter keyword, search in Telugu or English, or clear the category filter.',
          loadingPreview: 'Loading preview from Google Drive...',
          noPreviewAvailable: (label) => `No in-browser preview for this one — it's hosted on ${label}.`,
          slowPreviewHint: (mb) => `This is a large file (${mb} MB) — it may take a little longer to load.`,
          iosPreviewHint: "iPhone/iPad Safari can sometimes show this preview blank — if nothing appears above, use the link below.",
          modalHint: 'Reading inside your browser — no download required.',
          modalHintExternal: 'Hosted on another site — opens in a new tab.',
          modalHintExternalMulti: 'Hosted on more than one site — pick whichever you prefer.',
          modalHintAudio: (label) => `Listening inline — the original is hosted on ${label}.`,
          modalHintPhoto: (label) => `Viewing inline — the original is hosted on ${label}.`,
          modalFallback: 'Trouble viewing? Open directly in Google Drive ↗',
          modalFallbackExternal: (label, fmt) =>
            fmt === 'audio' ? `Listen on ${label} ↗` : fmt === 'photo' ? `View on ${label} ↗` : `Read the full text on ${label} ↗`,
          altSourcesLabel: 'Also available on:',
          chooseSourceLabel: 'This book is available from more than one source — no in-browser preview, choose where to read it:',
          closeLabel: 'Close preview',
          footerCreator: '<strong>Web Catalog &amp; Curation:</strong> Created by <strong>Dr. Sunil Vemuri &amp; Prof. Rao Vemuri</strong>. Site code licensed under <a href="https://github.com/sunil-vemuri/telugu-books-catalog/blob/main/LICENSE" target="_blank" rel="noopener noreferrer">MIT</a>; curated bilingual descriptions &amp; metadata under <a href="https://creativecommons.org/licenses/by/4.0/" target="_blank" rel="noopener noreferrer">CC BY 4.0</a>.',
          footerSources: (labels) => {
            if (!labels.length) return '';
            const parts = labels.map((l) => {
              const info = SOURCE_INFO[l];
              const name = info
                ? `<a href="${info.url}" target="_blank" rel="noopener noreferrer">${info.en}</a>`
                : l;
              return `${name} (${(SOURCE_COUNTS.get(l) || 0).toLocaleString()})`;
            });
            return `<strong>Sources:</strong> This catalog is an independent searchable web index linking out to content — books, essays, audio, and photos — from ${parts.join(', ')}.`;
          },
          footerDisclaimer: 'No files are hosted on this site. Everything links out directly to its original source; copyrights to the underlying works and cover artwork remain strictly with their respective authors, translators, publishers, performers, or the public domain. For corrections or removal requests, please open an issue on <a href="https://github.com/sunil-vemuri/telugu-books-catalog/issues" target="_blank" rel="noopener noreferrer">GitHub Issues</a>.',
        },
        te: {
          pageTitle: 'తెలుగు సాహిత్య సంపద — Telugu Literary Commons',
          siteTitle: 'తెలుగు సాహిత్య సంపద',
          siteSubtitle: (total, archives) =>
            `Telugu Literary Commons · ${archives.toLocaleString()} ఆర్కైవ్‌లలో ${total.toLocaleString()} రచనలు`,
          introSummaryLine: (c, cats) => `${joinFormatParts([
            c.book ? `${c.book.toLocaleString()} ఉచిత తెలుగు పుస్తకాలు` : null,
            c.essay ? `${c.essay.toLocaleString()} వ్యాసాలు` : null,
            c.audio ? `${c.audio.toLocaleString()} ఆడియో రికార్డింగులు` : null,
            c.photo ? `${c.photo.toLocaleString()} చిత్ర సంపద` : null,
          ].filter(Boolean))}, ${cats} విభాగాలలో — వెదకండి, చదవండి, వినండి & చూడండి, నేరుగా బ్రౌజర్‌లోనే`,
          introSummary: () =>
            `ప్రతి రూపంలోనూ, ప్రతి ప్రక్రియలోనూ — రామాయణం, మహాభారతం, భగవద్గీత, భాగవతం, వేదాలు, ఉపనిషత్తులు, పురాణాలు, యోగం &amp; తత్త్వం, శతకాలు, కావ్యాలు, కథలు, జీవిత చరిత్రలు, చరిత్ర, విజ్ఞానం, పిల్లల పుస్తకాలు మరియు సామాజిక అవగాహన వంటి అంశాలను కలిగి ఉంది.`,
          introSource: (labels) => {
            const extra = labels
              .map((l) => {
                const info = SOURCE_INFO[l];
                return info ? `<a href="${info.url}" target="_blank" rel="noopener noreferrer">${info.te}</a>` : l;
              })
              .join(', ');
            return `ఈ కంటెంట్ పలు ఉచిత, బహిరంగంగా అందుబాటులో ఉన్న మూలాల నుండి — <a href="https://www.freegurukul.org" target="_blank" rel="noopener noreferrer">ఉచిత గురుకుల విద్యా ఫౌండేషన్</a> వారి <em>3500 ఉచిత తెలుగు పుస్తకాల (V5.0)</em> జాబితాతో సహా${extra ? `, మరియు ${extra}` : ''} — సేకరించబడింది.`;
          },
          skipToBooks: 'ఫలితాలకు వెళ్ళండి',
          homeLinkAria: 'తెలుగు సాహిత్య సంపద — హోమ్ (అన్ని ఫిల్టర్లు తొలగించు)',
          booksHeading: 'జాబితా ఫలితాలు',
          textSizeLabel: 'అక్షరాల పరిమాణం',
          searchLabel: 'పేరు, రచయిత, ప్రచురణకర్త లేదా అంశం వెదకండి',
          sortLabel: 'క్రమం ఎంచుకోండి',
          subCatsLabel: 'ఉప విభాగాలు',
          searchPlaceholder: 'పేరు, రచయిత లేదా అంశం వెదకండి...',
          allFormats: 'అన్ని రూపాలు',
          formatEssay: 'వ్యాసం',
          formatAudio: 'ఆడియో',
          formatPhoto: 'ఫోటో',
          allEras: 'అన్ని కాలాలు',
          savedChip: (n) => `సేవ్ చేసినవి (${n})`,
          confirmedOpenChip: (n) => `✓ ఓపెన్ లైసెన్స్ (${n.toLocaleString()})`,
          confirmedOpenChipTitle: 'నిర్ధారిత ఓపెన్ లైసెన్స్ ఉన్న రచనలు మాత్రమే చూపించు',
          themeToggleToLight: 'లైట్ థీమ్‌కు మార్చు',
          themeToggleToDark: 'డార్క్ థీమ్‌కు మార్చు',
          rightsPillLabel: { open: '✓ ఓపెన్ లైసెన్స్', 'link-only': 'లింక్ మాత్రమే', restricted: 'పరిమితం' },
          provPillLabel: { human: '★ పండిత పరిశీలన', 'source-api': 'మూల ఆర్కైవ్', ai: 'AI-సహాయం' },
          spotlightSub: 'ఈ సేకరణలోని విశిష్ట రచనలు, రచయితలపై ఎంపిక చేసిన ప్రత్యేక వీక్షణం',
          spotlightBadgeAria: 'ప్రత్యేక ఎంపిక',
          spotlightEmptyFormat: 'ప్రస్తుతం ఈ ఫార్మాట్‌లో ప్రత్యేక వీక్షణ రచనలు లేవు — "అన్ని ఫార్మాట్‌లు" ఎంచుకోండి.',
          spotlightHeading: 'ప్రత్యేక వీక్షణం',
          allInGroup: (name, n) => `అన్ని ${name} (${n})`,
          moreDesc: 'మరిన్ని',
          lessDesc: 'తక్కువ',
          filterByAuthor: (a) => `${a} — ఈ వ్యక్తి రచనలు చూడండి`,
          authorPrefix: 'రచన',
          driveAria: (title) => `డ్రైవ్: ${title} (కొత్త ట్యాబ్‌లో తెరుచుకుంటుంది)`,
          readAria: (title, fmt) => `${ACTION_LABELS.te[fmt] || ACTION_LABELS.te.book}: ${title}`,
          previewIframeTitle: (title) => `${title} PDF ప్రివ్యూ`,
          saveBook: 'తర్వాత కోసం సేవ్ చేయండి',
          savedBook: 'సేవ్ చేయబడింది',
          saveShort: 'సేవ్',
          savedShort: 'సేవ్ అయింది',
          copyLink: 'లింక్ కాపీ',
          copyLinkTitle: 'ఈ అంశం డైరెక్ట్ లింక్ కాపీ చేయి',
          askAiLabel: 'ChatGPTని అడగండి',
          askAiTitle: (title) => `"${title}" గురించి ChatGPTని అడగండి (మీ స్వంత ఖాతాతో కొత్త ట్యాబ్‌లో తెరుచుకుంటుంది)`,
          copiedShort: 'కాపీ అయింది!',
          toastCopied: (title) => `"${title}" డైరెక్ట్ లింక్ కాపీ అయింది`,
          toastSaved: (title) => `"${title}" సేవ్ చేయబడింది`,
          toastRemoved: (title) => `"${title}" సేవ్ చేసినవాటి నుండి తొలగించబడింది`,
          toastAuthorFilter: (a) => `"${a}" కి సరిపోలిన ఫలితాలు చూపబడుతున్నాయి`,
          toastOpeningExternal: (label) => `${label}లో తెరుచుకుంటోంది…`,
          emptySavedTitle: 'ఇంకా ఏమీ సేవ్ చేయలేదు',
          emptySavedHint: 'తర్వాత కోసం సేవ్ చేయడానికి ఏదైనా అంశం పై ఉన్న బుక్‌మార్క్ గుర్తును క్లిక్ చేయండి.',
          backToTop: 'పైకి వెళ్ళు',
          sortOptions: {
            featured: 'క్రమం: ప్రముఖమైనవి',
            'title-asc': 'క్రమం: పేరు (అ → హ)',
            'author-asc': 'క్రమం: రచయిత (అ → హ)',
            'year-desc': 'క్రమం: సంవత్సరం (కొత్తవి ముందు)',
            'year-asc': 'క్రమం: సంవత్సరం (పాతవి ముందు)',
          },
          showingCount: (shown, filtered, total) =>
            filtered === total
              ? `మొత్తం <strong>${total.toLocaleString()}</strong> అంశాలలో <strong>${shown.toLocaleString()}</strong> చూపబడుతున్నాయి`
              : `సరిపోలిన <strong>${filtered.toLocaleString()}</strong> అంశాలలో <strong>${shown.toLocaleString()}</strong> చూపబడుతున్నాయి (మొత్తం ${total.toLocaleString()})`,
          resetFilters: 'ఫిల్టర్లు తొలగించు',
          filtersLabel: 'ఫిల్టర్లు',
          pagesLabel: (p) => `${p.toLocaleString()} పేజీలు`,
          sizeLabel: (s) => `${s} MB`,
          readBtn: (fmt) => ACTION_LABELS.te[fmt] || ACTION_LABELS.te.book,
          driveBtn: 'డ్రైవ్',
          openInDrive: 'Google Drive లో తెరవండి ↗',
          openExternal: (label) => `${label} లో తెరవండి ↗`,
          loadMore: (rem) => `మరిన్ని చూపించు (ఇంకా ${rem.toLocaleString()})`,
          emptyTitle: 'సరిపోయే ఫలితాలు కనుగొనబడలేదు',
          emptyHint: 'మరొక పదంతో వెదకండి లేదా విభాగం ఫిల్టర్‌ను తొలగించండి.',
          loadingPreview: 'Google Drive నుండి లోడ్ అవుతోంది...',
          noPreviewAvailable: (label) => `దీనికి బ్రౌజర్‌లో ప్రివ్యూ లేదు — ఇది ${label}లో లభ్యం.`,
          slowPreviewHint: (mb) => `ఇది పెద్ద ఫైల్ (${mb} MB) — లోడ్ కావడానికి కొంచెం ఎక్కువ సమయం పట్టవచ్చు.`,
          iosPreviewHint: 'iPhone/iPad Safariలో ఈ ప్రివ్యూ ఖాళీగా కనిపించవచ్చు — పైన ఏమీ కనిపించకపోతే, కింద ఉన్న లింక్ వాడండి.',
          modalHint: 'డౌన్‌లోడ్ అవసరం లేకుండా నేరుగా బ్రౌజర్‌లో చదవండి.',
          modalHintExternal: 'ఇది వేరొక సైట్‌లో లభ్యం — కొత్త ట్యాబ్‌లో తెరుచుకుంటుంది.',
          modalHintExternalMulti: 'ఇది ఒకటి కంటే ఎక్కువ సైట్లలో లభ్యం — మీకు నచ్చినది ఎంచుకోండి.',
          modalHintAudio: (label) => `ఇక్కడే వినవచ్చు — అసలు మూలం ${label}లో ఉంది.`,
          modalHintPhoto: (label) => `ఇక్కడే చూడవచ్చు — అసలు మూలం ${label}లో ఉంది.`,
          modalFallback: 'కనిపించకపోతే Google Drive లో నేరుగా తెరవండి ↗',
          modalFallbackExternal: (label, fmt) =>
            fmt === 'audio' ? `${label}లో వినండి ↗` : fmt === 'photo' ? `${label}లో చూడండి ↗` : `పూర్తి పాఠ్యం ${label}లో చదవండి ↗`,
          altSourcesLabel: 'ఇక్కడ కూడా లభ్యం:',
          chooseSourceLabel: 'ఈ పుస్తకం ఒకటి కంటే ఎక్కువ మూలాల్లో లభ్యం — బ్రౌజర్‌లో ప్రివ్యూ లేదు, మీరు చదవాలనుకునే మూలాన్ని ఎంచుకోండి:',
          closeLabel: 'మూసివేయి',
          footerCreator: '<strong>వెబ్ సూచిక &amp; కూర్పు:</strong> <strong>డా. సునీల్ వేమూరి &amp; ప్రొఫెసర్ రావు వేమూరి</strong>. వెబ్ కోడ్ <a href="https://github.com/sunil-vemuri/telugu-books-catalog/blob/main/LICENSE" target="_blank" rel="noopener noreferrer">MIT</a> లైసెన్స్ క్రింద, తెలుగు/ఆంగ్ల పుస్తక వివరణలు <a href="https://creativecommons.org/licenses/by/4.0/" target="_blank" rel="noopener noreferrer">CC BY 4.0</a> క్రింద అందుబాటులో ఉన్నాయి.',
          footerSources: (labels) => {
            if (!labels.length) return '';
            const parts = labels.map((l) => {
              const info = SOURCE_INFO[l];
              const name = info
                ? `<a href="${info.url}" target="_blank" rel="noopener noreferrer">${info.te}</a>`
                : l;
              return `${name} (${(SOURCE_COUNTS.get(l) || 0).toLocaleString()})`;
            });
            return `<strong>మూలాలు:</strong> ఈ జాబితా ${parts.join(', ')} నుండి పుస్తకాలు, వ్యాసాలు, ఆడియో, ఫోటోలు వంటి కంటెంట్‌ను లింక్ చేసే ఒక స్వతంత్ర వెబ్ సూచిక.`;
          },
          footerDisclaimer: 'ఈ వెబ్‌సైట్‌లో ఎలాంటి ఫైళ్లు హోస్ట్ చేయబడలేదు. ప్రతి అంశం దాని మూల వెబ్‌సైట్‌కు నేరుగా లింక్ చేయబడుతుంది; కంటెంట్ మరియు ముఖచిత్రాల కాపీరైట్ హక్కులు సంబంధిత రచయితలు, అనువాదకులు, ప్రచురణకర్తలు, కళాకారులు లేదా పబ్లిక్ డొమైన్‌కు చెందుతాయి. సవరణలు లేదా తొలగింపు అభ్యర్థనల కోసం <a href="https://github.com/sunil-vemuri/telugu-books-catalog/issues" target="_blank" rel="noopener noreferrer">GitHub Issues</a> లో తెలియజేయండి.',
        },
      };

      const STORAGE_LANG_KEY = 'telugu_catalog_lang';
      const STORAGE_BOOKMARKS_KEY = 'telugu_catalog_bookmarks';
      const STORAGE_SCALE_KEY = 'telugu_catalog_text_scale';

      function loadBookmarks() {
        try {
          const raw = JSON.parse(localStorage.getItem(STORAGE_BOOKMARKS_KEY) || '[]');
          if (Array.isArray(raw)) return new Set(raw.map(Number).filter(Number.isFinite));
        } catch (_) {}
        return new Set();
      }

      function persistBookmarks() {
        try {
          localStorage.setItem(STORAGE_BOOKMARKS_KEY, JSON.stringify([...state.bookmarks]));
        } catch (_) {}
      }

      function slugify(str) {
        return str
          .toLowerCase()
          .replace(/[^a-z0-9]+/g, '-')
          .replace(/^-+|-+$/g, '');
      }

      const CAT_SLUGS = CATEGORIES.map((c) => slugify(c.en));

      // Order leads with broadly-appealing, non-devotional shelves (stories,
      // children, general nonfiction) rather than opening on religion/classics
      // -- comparable Telugu platforms (Kinige, pustakam.org) treat devotional
      // content as one peer category among several, never the lead group.
      const CATEGORY_GROUPS = [
        {
          id: 'stories',
          en: 'Stories, Novels & Humor',
          te: 'కథలు, నవలలు & హాస్యం',
          art: 'collections/fiction.jpg',
          cats: ['Stories', 'Novels', 'Humor & Satire'],
        },
        {
          id: 'children',
          en: 'Children & Young Readers',
          te: 'పిల్లలు & యువ పాఠకులు',
          art: 'collections/children.jpg',
          // Combines two whole categories of genuine children's reading material (cats)
          // with a hand-picked, cross-cutting set of age-appropriate items from OTHER
          // subject categories (catalogNos) -- those books still file under (and are
          // findable via) their own real subject category too. Parenting/child-development
          // titles written for adults live in their own separate category under Society,
          // not here.
          cats: ["Children's Picture Books", "Children's Stories & Folk Tales"],
          catalogNos: [
            858, 860, 873, 877, 981, 1041, 1160, 1174, 1260, 1329, 1516, 1775,
            1878, 1895, 1917, 1927, 1934, 1935, 1975, 1976,
            2021, 2022, 2025, 2028, 2030, 2047, 2049, 2051, 2054, 2057, 2070, 2080,
            2081, 2082, 2083, 2084, 2086, 2088, 2089, 2090, 2091, 2092, 2099, 2103,
            2106, 2111, 2114, 2115, 2119, 2120, 2130,
            2184, 2308, 2475, 2484,
            2509, 2511, 2532,
            2587, 2597, 2691, 2692, 2712, 2776, 2786,
            2828, 2840, 2842, 2852, 2858, 2863,
            2870, 2920, 2964, 2983,
            3033, 3034, 3077, 3078, 3079,
            3107, 3108, 3152, 3169, 3171,
            3172, 3179, 3180, 3181, 3182, 3184, 3185, 3186, 3187, 3188, 3189, 3190,
            3191, 3192, 3193, 3194, 3195, 3196, 3197, 3198, 3199, 3200, 3202, 3203,
            3204, 3205, 3207, 3208, 3210,
            3287, 3304, 3307, 3332, 3339, 3341,
            // StoryWeaver (Pratham Books) bulk-add: all 983 are genuine children's
            // picture books, unlike the broader "Children" category.
            ...Array.from({ length: 983 }, (_, i) => 17791 + i),
          ],
        },
        {
          id: 'society',
          en: 'Society, History & Learning',
          te: 'సమాజం, చరిత్ర & విజ్ఞానం',
          art: 'collections/society.jpg',
          cats: ['Social Awareness', 'Science & Knowledge', 'Women', 'History', 'Personality Development', 'Magazines & Periodicals', 'Art & Illustration', 'Travel Writing', 'Cooking', 'Conference Proceedings', 'Parenting & Child Development', 'Pamphlets & Ephemera', 'Language & Grammar', 'Language & Proverbs'],
        },
        {
          id: 'essays',
          en: 'Essays, Criticism & Interviews',
          te: 'వ్యాసాలు, సమీక్షలు & ముఖాముఖీలు',
          art: 'collections/essays.jpg',
          cats: ['Essays & Criticism', 'Interviews & Profiles'],
        },
        {
          id: 'poetry',
          en: 'Poetry, Drama & Classics',
          te: 'కవిత్వం, నాటకం & కావ్యాలు',
          art: 'collections/poetry.jpg',
          cats: ['Modern Poetry', 'Classical Poetry (Kavyalu)', 'Shatakalu (Century Verses)', 'Dramas & Plays', 'Poets', 'Quotes & Aphorisms'],
        },
        {
          id: 'epics',
          en: 'Epics & Scriptures',
          te: 'ఇతిహాసాలు & పురాణాలు',
          art: 'collections/epics.jpg',
          cats: ['Ramayana', 'Bhagavatam', 'Bhagavad Gita', 'Mahabharata', 'Puranas', 'Gitas'],
        },
        {
          id: 'saints',
          en: 'Saints, Deities & Biographies',
          te: 'గురువులు, దేవతలు & జీవిత చరిత్రలు',
          art: 'collections/saints.jpg',
          cats: ['Gurus', 'Biographies', 'Deities', 'Devotees', 'Christian Literature', 'Islamic Literature'],
        },
        {
          id: 'vedas',
          en: 'Vedas & Classical Knowledge',
          te: 'వేదాలు & శాస్త్రాలు',
          art: 'collections/vedas.jpg',
          cats: ['Vedas', 'Upanishads', 'Vedangas', 'Upavedangas', 'Upavedas', 'Dharma'],
        },
        {
          id: 'yoga',
          en: 'Yoga & Spiritual Paths',
          te: 'యోగ & సాధన',
          art: 'collections/yoga.jpg',
          cats: ['Jnana Yoga', 'Bhakti Yoga', 'Karma Yoga', 'Raja Yoga'],
        },
        {
          id: 'music',
          en: 'Music & Devotional Songs',
          te: 'సంగీతం & భక్తి గీతాలు',
          art: 'collections/devotional_music.jpg',
          cats: ['Devotional Songs & Keerthanas', 'Classical & Light Music'],
        },
        {
          id: 'recordings',
          en: 'Radio, Recordings & Performances',
          te: 'రేడియో, రికార్డింగులు & ప్రదర్శనలు',
          art: 'collections/music.jpg',
          cats: [
            'AIR Radio Dramas & Features', 'Folk & Harikatha',
            'Audiobooks', "Children's Audio & Programs",
          ],
        },
      ];

      const GROUP_BY_ID = new Map();
      const CAT_TO_GROUP = new Map();
      CATEGORY_GROUPS.forEach((g) => {
        // A group can combine a whole-category partition (cats, each book still files
        // under its own real subject category via CAT_TO_GROUP) with a hand-picked,
        // cross-cutting set of catalog numbers from other categories (catalogNos) —
        // membership in the group is the union of both.
        const indices = [];
        (g.cats || []).forEach((name) => {
          const idx = CATEGORIES.findIndex((c) => c.en === name);
          if (idx !== -1) {
            indices.push(idx);
            CAT_TO_GROUP.set(idx, g.id);
          }
        });
        g.indices = indices;
        g.indexSet = new Set(indices);
        g.noSet = new Set(g.catalogNos || []);
        g.count = BOOKS.reduce((n, b) => n + ((g.indexSet.has(b.catIdx) || g.noSet.has(b.no)) ? 1 : 0), 0);
        GROUP_BY_ID.set(g.id, g);
      });

      function resolveCategoryParam(val) {
        if (!val || val === 'all') return 'all';
        const trimmed = val.trim();
        const low = trimmed.toLowerCase();
        if (low.startsWith('group:')) {
          const gid = low.slice(6);
          if (GROUP_BY_ID.has(gid)) return `group:${gid}`;
        }
        if (GROUP_BY_ID.has(low)) return `group:${low}`;
        if (/^\d+$/.test(trimmed)) {
          const idx = Number(trimmed);
          if (idx >= 0 && idx < CATEGORIES.length) return String(idx);
        }
        const slug = slugify(low);
        const bySlug = CAT_SLUGS.indexOf(slug);
        if (bySlug !== -1) return String(bySlug);
        const byTe = CATEGORIES.findIndex((c) => c.te.toLowerCase() === low);
        if (byTe !== -1) return String(byTe);
        return 'all';
      }

      // Compute a diverse, curated Featured rank:
      // 1) Books with real illustrated covers interleaved round-robin across the 11 collections
      // 2) Books with grounded author + year interleaved across collections
      // 3) Remaining books cleanly ordered
      const FEATURED_RANK = new Map();
      (() => {
        const groupIds = CATEGORY_GROUPS.map((g) => g.id);
        const tierBuckets = [new Map(), new Map(), new Map()];
        groupIds.forEach((gid) => {
          tierBuckets[0].set(gid, []);
          tierBuckets[1].set(gid, []);
          tierBuckets[2].set(gid, []);
        });
        BOOKS.forEach((b) => {
          const gid = CAT_TO_GROUP.get(b.catIdx) || groupIds[0];
          const hasCover = Boolean(REAL_COVERS[String(b.no)]);
          const tier = hasCover ? 0 : (b.authorEn && b.yearNum ? 1 : 2);
          tierBuckets[tier].get(gid).push(b);
        });
        let rank = 0;
        tierBuckets.forEach((buckets) => {
          let added = true;
          let idx = 0;
          while (added) {
            added = false;
            for (const gid of groupIds) {
              const arr = buckets.get(gid);
              if (idx < arr.length) {
                FEATURED_RANK.set(arr[idx].no, rank++);
                added = true;
              }
            }
            idx++;
          }
        });
      })();

      const state = {
        lang: (() => {
          try {
            return localStorage.getItem(STORAGE_LANG_KEY) === 'te' ? 'te' : 'en';
          } catch (_) {
            return 'en';
          }
        })(),
        textScale: (() => {
          try {
            const v = localStorage.getItem(STORAGE_SCALE_KEY);
            return v === 'lg' || v === 'xl' ? v : 'md';
          } catch (_) {
            return 'md';
          }
        })(),
        query: '',
        category: 'all',
        format: 'all',
        era: 'all',
        savedOnly: false,
        confirmedOpenOnly: false,
        theme: document.documentElement.getAttribute('data-theme') === 'light' ? 'light' : 'dark',
        sort: 'featured',
        visibleCount: PAGE_SIZE,
        filtered: BOOKS,
        activeBook: null,
        bookmarks: loadBookmarks(),
      };

      // DOM refs
      const el = {
        skipLink: document.getElementById('skipLink'),
        brandHomeLink: document.getElementById('brandHomeLink'),
        homeSection: document.getElementById('homeSection'),
        homeSelector: document.getElementById('homeSelector'),
        spotlightSection: document.getElementById('spotlightSection'),
        spotlightSub: document.getElementById('spotlightSub'),
        spotlightGrid: document.getElementById('spotlightGrid'),
        collectionsSection: document.getElementById('collectionsSection'),
        categoryNote: document.getElementById('categoryNote'),
        booksHeading: document.getElementById('booksHeading'),
        textSizeGroup: document.getElementById('textSizeGroup'),
        siteTitle: document.getElementById('siteTitle'),
        siteSubtitle: document.getElementById('siteSubtitle'),
        themeToggleBtn: document.getElementById('themeToggleBtn'),
        confirmedOpenChip: document.getElementById('confirmedOpenChip'),
        introSummary: document.getElementById('introSummary'),
        introSource: document.getElementById('introSource'),
        introSummaryLine: document.getElementById('introSummaryLine'),
        langEnBtn: document.getElementById('langEnBtn'),
        langTeBtn: document.getElementById('langTeBtn'),
        searchLabel: document.getElementById('searchLabel'),
        sortLabel: document.getElementById('sortLabel'),
        searchInput: document.getElementById('searchInput'),
        clearSearchBtn: document.getElementById('clearSearchBtn'),
        sortSelect: document.getElementById('sortSelect'),
        formatChips: document.getElementById('formatChips'),
        eraChips: document.getElementById('eraChips'),
        savedChip: document.getElementById('savedChip'),
        subChips: document.getElementById('subChips'),
        resultsCount: document.getElementById('resultsCount'),
        resetFiltersBtn: document.getElementById('resetFiltersBtn'),
        filtersToggleBtn: document.getElementById('filtersToggleBtn'),
        filtersToggleLabel: document.getElementById('filtersToggleLabel'),
        filtersActiveBadge: document.getElementById('filtersActiveBadge'),
        filtersPanel: document.getElementById('filtersPanel'),
        mainGridSection: document.getElementById('mainGridSection'),
        booksGrid: document.getElementById('booksGrid'),
        emptyState: document.getElementById('emptyState'),
        emptyTitle: document.getElementById('emptyTitle'),
        emptyHint: document.getElementById('emptyHint'),
        loadMoreWrap: document.getElementById('loadMoreWrap'),
        loadMoreBtn: document.getElementById('loadMoreBtn'),
        previewDialog: document.getElementById('previewDialog'),
        previewTitle: document.getElementById('previewTitle'),
        previewMeta: document.getElementById('previewMeta'),
        previewBadges: document.getElementById('previewBadges'),
        previewDesc: document.getElementById('previewDesc'),
        modalBookmarkBtn: document.getElementById('modalBookmarkBtn'),
        modalShareBtn: document.getElementById('modalShareBtn'),
        modalDriveLink: document.getElementById('modalDriveLink'),
        modalFooterDriveLink: document.getElementById('modalFooterDriveLink'),
        modalAltSources: document.getElementById('modalAltSources'),
        modalAltSourcesLabel: document.getElementById('modalAltSourcesLabel'),
        modalCloseBtn: document.getElementById('modalCloseBtn'),
        previewLoading: document.getElementById('previewLoading'),
        previewLoadingText: document.getElementById('previewLoadingText'),
        previewSpinner: document.getElementById('previewSpinner'),
        previewSlowHint: document.getElementById('previewSlowHint'),
        previewExternalHint: document.getElementById('previewExternalHint'),
        previewIframe: document.getElementById('previewIframe'),
        previewMedia: document.getElementById('previewMedia'),
        modalHint: document.getElementById('modalHint'),
        footerCreator: document.getElementById('footerCreator'),
        footerSources: document.getElementById('footerSources'),
        footerDisclaimer: document.getElementById('footerDisclaimer'),
        backToTopBtn: document.getElementById('backToTopBtn'),
        toast: document.getElementById('toast'),
      };

      const BOOKMARK_SVG = '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M19 21l-7-5-7 5V5a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2z"/></svg>';
      const SHARE_SVG = '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71"/><path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71"/></svg>';
      // Sparkle -- the now-common "AI" glyph convention (Gemini, Copilot, Notion AI);
      // the spotlight badge used to use a sparkle emoji too, which read as the same
      // "AI" cue on the wrong button, so it moved here and Spotlight got a ribbon.
      const ASK_AI_SVG = '<svg width="15" height="15" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M12 2c.9 3.6 2.1 5.4 5.4 6.6-3.3 1.2-4.5 3-5.4 6.6-.9-3.6-2.1-5.4-5.4-6.6C9.9 7.4 11.1 5.6 12 2z"/><path d="M19 15c.4 1.6 1 2.3 2.4 2.8-1.4.5-2 1.2-2.4 2.8-.4-1.6-1-2.3-2.4-2.8 1.4-.5 2-1.2 2.4-2.8z"/></svg>';
      // Ribbon/medal -- reads as "editor's pick" without any AI connotation.
      const SPOTLIGHT_SVG = '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="8" r="6"/><path d="M8.5 13.5L7 22l5-3 5 3-1.5-8.5"/></svg>';
      const CHECK_SVG = '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><polyline points="20 6 9 17 4 12"/></svg>';

      const COVER_ICONS = {
        lotus: '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3c-2.5 3.5-3.5 7-3.5 10.5 0 2.5 1.5 4.5 3.5 5.5 2-1 3.5-3 3.5-5.5C15.5 10 14.5 6.5 12 3z"/><path d="M8.5 14C5.5 13 3.5 10.5 3 8c3.2.4 5.5 1.8 6.5 4"/><path d="M15.5 14c3-1 5-3.5 5.5-6-3.2.4-5.5 1.8-6.5 4"/><path d="M5 19h14"/></svg>',
        flame: '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3c2.5 3 4 5.2 4 8a4 4 0 1 1-8 0c0-2.8 1.5-5 4-8z"/><path d="M5 18c2 2 12 2 14 0"/></svg>',
        sun: '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2v3M12 19v3M4.9 4.9l2.1 2.1M17 17l2.1 2.1M2 12h3M19 12h3M4.9 19.1L7 17M17 7l2.1-2.1"/></svg>',
        scroll: '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M8 21h12a2 2 0 0 0 2-2v-2H10v2a2 2 0 1 1-4 0V5a2 2 0 1 0-4 0v3h4"/><path d="M19 17V5a2 2 0 0 0-2-2H4"/></svg>',
        quill: '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20.2 3.8a6.5 6.5 0 0 0-9.2 0L4 10.8V20h9.2l7-7a6.5 6.5 0 0 0 0-9.2z"/><line x1="16" y1="8" x2="4" y2="20"/></svg>',
        book: '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M2 4h6a4 4 0 0 1 4 4v12a3 3 0 0 0-3-3H2z"/><path d="M22 4h-6a4 4 0 0 0-4 4v12a3 3 0 0 1 3-3h7z"/></svg>',
        music: '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M9 18V5l12-2v13"/><circle cx="6" cy="18" r="3"/><circle cx="18" cy="16" r="3"/></svg>',
        leaf: '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M11 20A7 7 0 0 1 4 13C4 7 11 3 20 3c0 9-4 17-9 17z"/><path d="M4 20l8-8"/></svg>',
        star: '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><polygon points="12 2 15.1 8.3 22 9.3 17 14.1 18.2 21 12 17.8 5.8 21 7 14.1 2 9.3 8.9 8.3 12 2"/></svg>',
        wheel: '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="2.5"/><path d="M12 3v6.5M12 14.5V21M3 12h6.5M14.5 12H21M5.6 5.6l4.6 4.6M13.8 13.8l4.6 4.6M18.4 5.6l-4.6 4.6M10.2 13.8l-4.6 4.6"/></svg>',
        pillar: '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 21h18M5 7h14M6 7v14M10 7v14M14 7v14M18 7v14M12 3l9 4H3l9-4z"/></svg>',
        globe: '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3a14 14 0 0 1 0 18M12 3a14 14 0 0 0 0 18"/></svg>',
        compass: '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"/><polygon points="16.2 7.8 14.1 14.1 7.8 16.2 9.9 9.9 16.2 7.8"/></svg>',
      };

      // The category icon above signals genre (same icon for a book, essay,
      // or recording in "Stories"); this corner badge signals format instead,
      // so audio/essay/photo items read differently from a plain book at a
      // glance.
      const FORMAT_OVERLAY_ICONS = {
        audio: '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 10v4h3.5l4.8 4V6l-4.8 4H4z" fill="currentColor" stroke="none"/><path d="M16.2 9a4.2 4.2 0 0 1 0 6"/><path d="M18.8 6.4a8 8 0 0 1 0 11.2"/></svg>',
        essay: '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M6 3h9l4 4v14a1 1 0 0 1-1 1H6a1 1 0 0 1-1-1V4a1 1 0 0 1 1-1z"/><path d="M14 3v5h5"/><path d="M8 13h8M8 16.5h8M8 9.5h3"/></svg>',
        photo: '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3" y="5" width="18" height="14" rx="2"/><circle cx="8.5" cy="10" r="1.6" fill="currentColor" stroke="none"/><path d="M3 16l5-4.5 4 3.3 4-3.8 5 4.5"/></svg>',
      };

      const CATEGORY_COVER_THEMES = {
        'Jnana Yoga': ['#1f3a60', '#12233d', 'lotus'],
        'Bhakti Yoga': ['#a63718', '#6e200b', 'flame'],
        'Gurus': ['#9c5514', '#633207', 'sun'],
        'Upavedas': ['#1e5e49', '#10382b', 'leaf'],
        'Dharma': ['#802238', '#4f1221', 'wheel'],
        'Vedangas': ['#7d4b18', '#4a2a0a', 'scroll'],
        'Poets': ['#5e2961', '#38153b', 'quill'],
        'Ramayana': ['#b53d1d', '#75210c', 'sun'],
        'Stories': ['#1b6066', '#0e393d', 'book'],
        'Essays & Criticism': ['#4b5c2e', '#2b351a', 'quill'],
        'Keerthanas (Devotional Songs)': ['#8c244c', '#57132d', 'music'],
        'Devotional Songs & Keerthanas': ['#8c244c', '#57132d', 'music'],
        'Classical & Light Music': ['#21557d', '#12334d', 'music'],
        'AIR Radio Dramas & Features': ['#73203f', '#451024', 'pillar'],
        'Folk & Harikatha': ['#2e593f', '#193625', 'leaf'],
        'Interviews & Profiles': ['#1d515e', '#0f3038', 'compass'],
        'Audiobooks': ['#4a2e70', '#2b1845', 'quill'],
        "Children's Audio & Programs": ['#b56512', '#753e08', 'star'],
        'Biographies': ['#5c3c28', '#362114', 'star'],
        'Vedas': ['#915c10', '#593606', 'scroll'],
        'Social Awareness': ['#2d4f70', '#193047', 'globe'],
        'Bhagavatam': ['#165070', '#0c3045', 'lotus'],
        'Deities': ['#a11f2e', '#63101a', 'flame'],
        'Science & Knowledge': ['#1d515e', '#0f3038', 'compass'],
        'Bhagavad Gita': ['#a85212', '#6b3107', 'wheel'],
        'Women': ['#8a2e49', '#57192b', 'lotus'],
        'Mahabharata': ['#7d1c1c', '#4a0d0d', 'wheel'],
        'Shatakalu (Century Verses)': ['#4a2e70', '#2b1845', 'quill'],
        'History': ['#6b4826', '#402913', 'pillar'],
        'Songs & Lyrics': ['#21557d', '#12334d', 'music'],
        'Upanishads': ['#283361', '#161c3b', 'flame'],
        'Quotes & Aphorisms': ['#3e5c33', '#23361b', 'star'],
        'Puranas': ['#8c3f1b', '#57240c', 'scroll'],
        'Dramas & Plays': ['#73203f', '#451024', 'pillar'],
        'Devotees': ['#9c3f24', '#632312', 'flame'],
        'Upavedangas': ['#2e593f', '#193625', 'leaf'],
        'Karma Yoga': ['#914319', '#59260b', 'wheel'],
        'Raja Yoga': ['#1c4170', '#0f2645', 'lotus'],
        'Personality Development': ['#1f5e54', '#103832', 'compass'],
        "Children's Picture Books": ['#b56512', '#753e08', 'star'],
        "Children's Stories & Folk Tales": ['#9c5a1a', '#623809', 'scroll'],
        'Parenting & Child Development': ['#1f5e54', '#103832', 'leaf'],
        'Classical Poetry (Kavyalu)': ['#692551', '#3d132f', 'quill'],
        'Modern Poetry': ['#1f5e8a', '#123c59', 'quill'],
        'Gitas': ['#945615', '#5c3309', 'sun'],
      };

      // Concise 1-sentence bilingual orientation guide for all 34 categories
      const CATEGORY_BLURBS = {
        'Bhagavad Gita': [
          'Verse-by-verse commentaries, translations, and spiritual discourses on Lord Krishna’s timeless counsel to Arjuna on duty, devotion, and self-knowledge.',
          'కర్తవ్యం, భక్తి, ఆత్మజ్ఞానాలపై శ్రీకృష్ణ భగవానుడు అర్జునునికి చేసిన గీతోపదేశంపై తెలుగు వ్యాఖ్యానాలు, అనువాదాలు మరియు ప్రవచనాలు.',
        ],
        'Bhagavatam': [
          'Editions, prose retellings, and commentaries on the Srimad Bhagavatam — including Bammera Potana’s beloved Telugu classic celebrating Krishna’s leelas and devotion.',
          'బమ్మెర పోతన మహాభాగవతంతో సహా శ్రీమద్భాగవత స్కంధాలు, వచన రచనలు, కృష్ణలీలలు మరియు భక్తి వ్యాఖ్యానాలు.',
        ],
        'Bhakti Yoga': [
          'Devotional treatises, stotras, vratas, and spiritual discourses exploring the path of loving devotion, prayer, and surrender to the Divine.',
          'భగవద్భక్తి, ప్రార్థన, వ్రతకల్పాలు, స్తోత్రాలు మరియు శరణాగతి మార్గాలను వివరించే ఆధ్యాత్మిక గ్రంథాలు.',
        ],
        'Biographies': [
          'Life stories of inspiring Indian leaders, freedom fighters, reformers, scholars, and legendary figures from ancient and modern history.',
          'స్వాతంత్ర్య సమరయోధులు, సంఘసంస్కర్తలు, పండితులు, పురాణ-చారిత్రక మహనీయుల స్ఫూర్తిదాయక జీవిత చరిత్రలు.',
        ],
        "Children's Picture Books": [
          'Short, illustrated early-reader picture books from Pratham Books\' StoryWeaver, openly licensed for young children to read themselves.',
          'చిన్నపిల్లలు స్వయంగా చదువుకునేందుకు ప్రథమ్ బుక్స్ స్టోరీవీవర్ నుండి వచ్చిన చిత్రసహిత చిన్న కథల పుస్తకాలు.',
        ],
        "Children's Stories & Folk Tales": [
          'Illustrated fables, moral tales, Panchatantra, Chandamama-style stories, and playful learning books crafted for young readers.',
          'బాలల కోసం నీతికథలు, పంచతంత్రం, వినోద-విజ్ఞాన కథలు మరియు సరళమైన తెలుగు బాలసాహిత్య పుస్తకాలు.',
        ],
        'Deities': [
          'Sacred legends, temple traditions (sthalapuranas), worship guides, and devotional works dedicated to Ganesha, Shiva, Vishnu, Devi, Venkateswara, Hanuman, and Ayyappa.',
          'గణపతి, శివుడు, విష్ణువు, అమ్మవారు, శ్రీవేంకటేశ్వరస్వామి, హనుమంతుడు, అయ్యప్ప వంటి దేవతల చరిత్రలు, క్షేత్రమహిమలు మరియు పూజావిధానాలు.',
        ],
        'Devotees': [
          'Moving biographies and accounts of great bhaktas — including Annamacharya, Tyagaraja, Ramadasu, Mirabai, Prahlada, and the Alvars and Nayanars.',
          'అన్నమయ్య, త్యాగరాజు, భక్తరామదాసు, మీరాబాయి, ప్రహ్లాదుడు, ఆళ్వారులు వంటి పరమభక్తుల హృద్యమైన జీవితగాథలు.',
        ],
        'Dharma': [
          'Classical Smritis, ethical treatises, and practical essays on Hindu dharma, righteous conduct, cultural heritage, and daily values.',
          'ధర్మశాస్త్రాలు, స్మృతులు, సదాచారం, భారతీయ సంస్కృతి మరియు నిత్యజీవిత ధార్మిక విలువలను బోధించే గ్రంథాలు.',
        ],
        'Dramas & Plays': [
          'Classic Telugu stage plays and Sanskrit dramatic translations — including Tirupati Venkata Kavulu’s Mahabharata plays, Kalidasa, and social dramas.',
          'తిరుపతి వేంకటకవుల పాండవోద్యోగ నాటకాలు, కాళిదాసు నాటకానువాదాలు మరియు ప్రసిద్ధ తెలుగు పద్య-గద్య నాటకాలు.',
        ],
        'Gitas': [
          'Sacred philosophical dialogues beyond the Bhagavad Gita — including the Ashtavakra Gita, Uddhava Gita, Avadhuta Gita, Ganesha Gita, and Guru Gita.',
          'భగవద్గీతతో పాటు అష్టావక్ర గీత, ఉద్ధవ గీత, అవధూత గీత, గణేశ గీత, గురుగీత వంటి ప్రసిద్ధ ఆధ్యాత్మిక గీతాలు.',
        ],
        'Gurus': [
          'Lives and teachings of revered spiritual masters — including Adi Shankara, Ramakrishna, Vivekananda, Ramana Maharshi, Shirdi Sai Baba, and Kanchi Paramacharya.',
          'ఆదిశంకరాచార్యులు, రామకృష్ణ పరమహంస, వివేకానందుడు, రమణ మహర్షి, షిర్డీ సాయిబాబా, కంచి పరమాచార్య వంటి సద్గురువుల చరిత్రలు, బోధనలు.',
        ],
        'History': [
          'Historical chronicles of Telugu kingdoms (Satavahanas, Kakatiyas, Vijayanagara), Indian civilization, freedom struggle, and cultural archaeology.',
          'శాతవాహన, కాకతీయ, విజయనగర సామ్రాజ్యాలతో పాటు ఆంధ్రదేశ మరియు భారతదేశ చరిత్ర, సంస్కృతి గ్రంథాలు.',
        ],
        'Jnana Yoga': [
          'Works on Advaita Vedanta, self-inquiry, non-dual wisdom, and contemplative philosophy illuminating the nature of the Self and consciousness.',
          'అద్వైత వేదాంతం, ఆత్మవిచారణ, బ్రహ్మవిద్య మరియు తత్త్వచింతనను లోతుగా వివరించే జ్ఞానయోగ గ్రంథాలు.',
        ],
        'Karma Yoga': [
          'Teachings on selfless action, duty without attachment, seva (service), and turning everyday work into spiritual practice.',
          'నిష్కామ కర్మ, స్వధర్మ ఆచరణ, నిస్వార్థ సేవ మరియు నిత్యకర్మలను ఆధ్యాత్మిక సాధనగా మలచుకునే విధానాలను బోధించే గ్రంథాలు.',
        ],
        'Keerthanas (Devotional Songs)': [
          'Classical Telugu devotional compositions and Carnatic kritis by Annamacharya, Tyagaraja, Bhadrachala Ramadasu, and other saint-composers.',
          'అన్నమాచార్యులు, త్యాగరాజు, భద్రాచల రామదాసు మొదలైన వాగ్గేయకారుల సంకీర్తనలు మరియు భక్తి గీతాలు.',
        ],
        'Devotional Songs & Keerthanas': [
          'Classical Telugu devotional compositions, Carnatic kritis, and All India Radio devotional broadcasts.',
          'వాగ్గేయకారుల సంకీర్తనలు, భక్తి గీతాలు మరియు ఆకాశవాణి భక్తి కార్యక్రమాలు.',
        ],
        'Classical & Light Music': [
          'Carnatic recitals, lyrical songs, lalita sangeetam, and vintage radio music broadcasts and gramophone recordings.',
          'శాస్త్రీయ సంగీత కచేరీలు, గేయాలు, లలిత సంగీతం మరియు ఆకాశవాణి సంగీత ప్రసారాలు, గ్రామఫోన్ రికార్డులు.',
        ],
        'AIR Radio Dramas & Features': [
          'All India Radio dramas, literary features (roopakam), and stage-drama performance recordings.',
          'ఆకాశవాణి నాటికలు, రూపకాలు మరియు రంగస్థల నాటక ప్రదర్శనల రికార్డింగులు.',
        ],
        'Folk & Harikatha': [
          'Folk performance traditions and harikatha storytelling archives, including All India Radio broadcasts.',
          'జానపద కళలు మరియు హరికథ కళాకారుల సంకలనం, ఆకాశవాణి ప్రసారాలతో సహా.',
        ],
        'Interviews & Profiles': [
          'Audio and video interviews and personality profiles of notable individuals, including All India Radio broadcasts.',
          'ప్రముఖుల ముఖాముఖి ఇంటర్వ్యూలు మరియు పరిచయ కార్యక్రమాలు, ఆకాశవాణి ప్రసారాలతో సహా.',
        ],
        'Audiobooks': [
          'Audio readings of literary works, letting classic and contemporary Telugu writing be heard, not just read.',
          'తెలుగు సాహిత్యాన్ని చదవడమే కాక వినిపించే ఆడియో పుస్తకాలు.',
        ],
        "Children's Audio & Programs": [
          "Children's songs, stories, and All India Radio programs recorded for young listeners.",
          'పిల్లల కోసం రికార్డ్ చేసిన పాటలు, కథలు మరియు ఆకాశవాణి బాలల కార్యక్రమాలు.',
        ],
        'Mahabharata': [
          'Editions, abridgments, and literary studies of Vyasa’s epic and the celebrated Telugu Andhra Mahabharatam by Nannaya, Tikkana, and Errana (Kavitrayam).',
          'వ్యాస మహాభారతం మరియు కవిత్రయం (నన్నయ, తిక్కన, ఎర్రన) రచించిన ఆంధ్ర మహాభారత పర్వాలు, వచన రచనలు, విమర్శలు.',
        ],
        'Personality Development': [
          'Practical guides to self-confidence, goal-setting, time management, youth empowerment, and positive character building.',
          'ఆత్మవిశ్వాసం, లక్ష్యసాధన, సమయపాలన, యువత మార్గదర్శనం మరియు వ్యక్తిత్వ వికాసానికి తోడ్పడే పుస్తకాలు.',
        ],
        'Parenting & Child Development': [
          'Practical guides for parents on raising, educating, and nurturing children -- not children\'s reading material itself.',
          'పిల్లలను పెంచడం, చదివించడం గురించి తల్లిదండ్రుల కోసం రాసిన ఆచరణాత్మక మార్గదర్శక పుస్తకాలు -- ఇవి పిల్లలు చదివే పుస్తకాలు కావు.',
        ],
        'Classical Poetry (Kavyalu)': [
          'Celebrated Telugu prabandhas and classical poetic masterpieces — including works by Peddana, Chemakura Venkata Kavi, Kalidasa, Jashuva, and Puttaparthi.',
          'అల్లసాని పెద్దన, చేమకూర వేంకటకవి, కాళిదాసు, జాషువ, పుట్టపర్తి మొదలైన మహాకవుల ప్రసిద్ధ ప్రబంధాలు మరియు కావ్యాలు.',
        ],
        'Modern Poetry': [
          'Contemporary free verse and short poems from eemaata and other webzines — a living, actively growing body of present-day Telugu poetry.',
          'ఈమాట వంటి అంతర్జాల పత్రికల నుండి సేకరించిన ఆధునిక కవితలు — నిరంతరం విస్తరిస్తున్న నేటి తెలుగు కవిత్వ సంకలనం.',
        ],
        'Poets': [
          'Literary biographies, critical appraisals, and anthologies celebrating classical and modern Telugu poets from Nannaya and Potana to Viswanatha and Sri Sri.',
          'నన్నయ, తిక్కన, పోతన, వేమన నుండి విశ్వనాథ, శ్రీశ్రీ వరకు ప్రాచీన-ఆధునిక తెలుగు కవుల జీవితాలు, సాహిత్య విమర్శలు.',
        ],
        'Puranas': [
          'Telugu renderings of the eighteen Mahapuranas and Upapuranas — rich compendiums of cosmology, sacred myths, temple lore, and ethics.',
          'అష్టాదశ మహాపురాణాలు మరియు ఉపపురాణాల తెలుగు అనువాదాలు; సృష్టివిజ్ఞానం, పౌరాణిక గాథలు, ధర్మసూక్ష్మాల సంకలనాలు.',
        ],
        'Quotes & Aphorisms': [
          'Treasuries of timeless wisdom, Sanskrit subhashitas, Telugu proverbs (sametalu), and inspiring maxims from sages and thinkers.',
          'సంస్కృత సుభాషితాలు, తెలుగు సామెతలు, మహనీయుల అమృతవాక్కులు మరియు జీవనసూక్తుల సంకలనాలు.',
        ],
        'Raja Yoga': [
          'Patanjali’s Yoga Sutras, pranayama, meditation manuals, and practical guides to mental stillness, concentration, and inner discipline.',
          'పతంజలి యోగసూత్రాలు, ప్రాణాయామం, ధ్యానపద్ధతులు మరియు మనోనిగ్రహ సాధనలను వివరించే రాజయోగ గ్రంథాలు.',
        ],
        'Ramayana': [
          'Valmiki Ramayana translations, Molla and Viswanatha traditions, Sundarakanda editions, and character studies of Sri Rama’s epic.',
          'వాల్మీకి రామాయణ అనువాదాలు, సుందరకాండ, మొల్ల రామాయణం మరియు శ్రీరామాయణ తత్త్వ విశ్లేషణ గ్రంథాలు.',
        ],
        'Science & Knowledge': [
          'Popular science, astronomy, mathematics, general knowledge, and curious-mind primers written in clear, accessible Telugu.',
          'విజ్ఞానశాస్త్రం, ఖగోళం, గణితం, ప్రకృతి రహస్యాలు మరియు సాధారణ పరిజ్ఞానాన్ని సరళ తెలుగులో అందించే పుస్తకాలు.',
        ],
        'Shatakalu (Century Verses)': [
          'Traditional Telugu “century” verse collections (~100 poems each) distilling ethics, devotion, and wit — including Vemana, Sumati, and Dasarathi Shatakams.',
          'వేమన, సుమతి, దాశరథి, కాళహస్తీశ్వర మొదలైన శతక కవుల నూరు పద్యాల నీతి, భక్తి మరియు లోకజ్ఞాన శతక సంపుటాలు.',
        ],
        'Social Awareness': [
          'Illustrated civic-awareness booklets on road safety, environment, health, youth well-being, family harmony, and community values.',
          'రహదారి భద్రత, పర్యావరణ పరిరక్షణ, ఆరోగ్యం, కుటుంబ విలువలు మరియు సామాజిక బాధ్యతపై అవగాహన పుస్తకాలు.',
        ],
        'Songs & Lyrics': [
          'Patriotic songs, folk ballads (janapada geyalu), lyrical poetry, and musical compositions from across Telugu culture.',
          'దేశభక్తి గేయాలు, జానపద గీతాలు, లలిత సంగీత రచనలు మరియు తెలుగు గేయసాహిత్య సంకలనాలు.',
        ],
        'Stories': [
          'Classic Telugu short-story collections, folklore, Vikramarka & Tenali Rama tales, humorous sketches, and moral narratives.',
          'తెలుగు కథా సంపుటాలు, జానపద కథలు, తెనాలి రామకృష్ణ, విక్రమార్క కథలు మరియు హాస్య-నీతి కథలు.',
        ],
        'Essays & Criticism': [
          'General-interest essays, literary criticism, cultural commentary, tributes and profiles of writers — mostly from contemporary Telugu magazines and journals.',
          'సాధారణ వ్యాసాలు, సాహిత్య విమర్శ, సాంస్కృతిక వ్యాఖ్యానం, రచయితలపై నివాళులు మరియు పరిచయ వ్యాసాలు — ఎక్కువగా ఆధునిక తెలుగు పత్రికల నుండి.',
        ],
        'Upanishads': [
          'Telugu translations and commentaries on the principal Upanishads (Isha, Kena, Katha, Mundaka, Mandukya, Taittiriya, Chandogya, Brihadaranyaka) — the philosophical heart of Vedanta.',
          'ఈశ, కేన, కఠ, ముండక, మాండూక్య, తైత్తిరీయ, ఛాందోగ్య, బృహదారణ్యక వంటి ప్రధాన ఉపనిషత్తుల తెలుగు వ్యాఖ్యానాలు.',
        ],
        'Upavedangas': [
          'The six classical Indian philosophical schools (Darshanas) — featuring the Brahma Sutras (Vedanta), Sri Bhashyam, Nyaya, Vaisheshika, Samkhya, and Mimamsa.',
          'బ్రహ్మసూత్రాలు (వేదాంతం), శ్రీభాష్యం, న్యాయ, వైశేషిక, సాంఖ్య, మీమాంస వంటి షడ్దర్శనాల తెలుగు ప్రామాణిక గ్రంథాలు.',
        ],
        'Upavedas': [
          'Applied classical sciences and arts — spanning Ayurveda (traditional medicine), Arthashastra (economics & statecraft), music, dance, and household traditions.',
          'ఆయుర్వేదం (వైద్యం), అర్థశాస్త్రం, సంగీత-నాట్య శాస్త్రాలు మరియు గృహస్థ-జీవన విజ్ఞానాన్ని వివరించే ఉపవేద గ్రంథాలు.',
        ],
        'Vedangas': [
          'Auxiliary disciplines of Vedic and linguistic study — covering phonetics, Telugu & Sanskrit grammar, etymology, prosody, Jyotisha (astronomy/astrology), and Vastu.',
          'శిక్ష, వ్యాకరణం, ఛందస్సు, నిరుక్తం, జ్యోతిషం, వాస్తు మరియు తెలుగు-సంస్కృత భాషాశాస్త్ర గ్రంథాలు.',
        ],
        'Vedas': [
          'Telugu translations, mantras, suktas (Purusha, Sri, Rudram), and scholarly introductions to the Rig, Yajur, Sama, and Atharva Vedas.',
          'ఋగ్, యజుర్, సామ, అధర్వణ వేద మంత్రాలు, పురుష-శ్రీ-రుద్ర సూక్తాలు మరియు వేదవిజ్ఞాన పరిచయ గ్రంథాలు.',
        ],
        'Women': [
          'Biographies of remarkable Indian women, classical heroines, and essays celebrating women’s education, leadership, health, and cultural contributions.',
          'భారతీయ ఆదర్శ మహిళల జీవిత చరిత్రలు, స్త్రీ విద్య, ఆరోగ్యం, సాధికారత మరియు సమాజంలో మహిళల పాత్రపై రచనలు.',
        ],
      };

      let toastTimer = null;
      function showToast(msg) {
        el.toast.textContent = msg;
        el.toast.classList.add('visible');
        clearTimeout(toastTimer);
        toastTimer = setTimeout(() => {
          el.toast.classList.remove('visible');
        }, 2400);
      }

      function buildBookShareUrl(bookNo) {
        try {
          const u = new URL(window.location.href);
          u.search = '';
          u.hash = '';
          u.searchParams.set('book', String(bookNo));
          if (state.lang === 'te') u.searchParams.set('lang', 'te');
          return u.toString();
        } catch (_) {
          return `?book=${bookNo}`;
        }
      }

      let isRestoringHistory = false;
      let closingFromHistory = false;
      let modalPushedHistory = false;

      function syncUrl(mode = 'replace') {
        if (mode === 'none' || isRestoringHistory) return;
        try {
          const u = new URL(window.location.href);
          u.search = '';
          if (state.lang === 'te') u.searchParams.set('lang', 'te');
          if (state.savedOnly) u.searchParams.set('saved', '1');
          if (state.confirmedOpenOnly) u.searchParams.set('open', '1');
          if (state.category !== 'all') {
            if (state.category.startsWith('group:')) {
              u.searchParams.set('cat', state.category.slice(6));
            } else {
              u.searchParams.set('cat', CAT_SLUGS[Number(state.category)]);
            }
          }
          if (state.query.trim()) u.searchParams.set('q', state.query.trim());
          if (state.sort !== 'featured') u.searchParams.set('sort', state.sort);
          if (state.activeBook && el.previewDialog.open) {
            u.searchParams.set('book', String(state.activeBook.no));
          }
          const nextUrl = u.pathname + u.search + u.hash;
          const currentUrl = window.location.pathname + window.location.search + window.location.hash;
          if (nextUrl === currentUrl) return;
          if (mode === 'push') {
            history.pushState(null, '', nextUrl);
          } else {
            history.replaceState(null, '', nextUrl);
          }
        } catch (_) {}
      }

      async function copyTextToClipboard(text) {
        if (navigator.clipboard && navigator.clipboard.writeText) {
          try {
            await navigator.clipboard.writeText(text);
            return true;
          } catch (_) {}
        }
        try {
          const ta = document.createElement('textarea');
          ta.value = text;
          ta.setAttribute('readonly', '');
          ta.style.position = 'fixed';
          ta.style.opacity = '0';
          document.body.appendChild(ta);
          ta.select();
          const ok = document.execCommand('copy');
          document.body.removeChild(ta);
          return ok;
        } catch (_) {
          return false;
        }
      }

      function catLabel(catIdx) {
        const c = CATEGORIES[catIdx];
        return state.lang === 'te' ? c.te : `${c.en} (${c.te})`;
      }

      function catShortLabel(catIdx) {
        const c = CATEGORIES[catIdx];
        return state.lang === 'te' ? c.te : c.en;
      }

      function applyTextScale(scale) {
        state.textScale = scale;
        if (scale === 'md') {
          document.body.removeAttribute('data-text-scale');
        } else {
          document.body.setAttribute('data-text-scale', scale);
        }
        el.textSizeGroup.querySelectorAll('.size-btn').forEach((btn) => {
          btn.setAttribute('aria-pressed', String(btn.dataset.scale === scale));
        });
      }

      function populateControls() {
        const t = STRINGS[state.lang];
        document.documentElement.lang = state.lang;
        document.title = t.pageTitle;
        el.skipLink.textContent = t.skipToBooks;
        el.brandHomeLink.setAttribute('aria-label', t.homeLinkAria);
        el.brandHomeLink.title = t.homeLinkAria;
        el.spotlightSub.textContent = t.spotlightSub;
        el.booksHeading.textContent = t.booksHeading;
        el.textSizeGroup.setAttribute('aria-label', t.textSizeLabel);
        el.searchLabel.textContent = t.searchLabel;
        el.sortLabel.textContent = t.sortLabel;
        el.subChips.setAttribute('aria-label', t.subCatsLabel);
        el.siteTitle.textContent = t.siteTitle;
        el.siteSubtitle.textContent = t.siteSubtitle(BOOKS.length, ALL_SOURCE_LABELS_BY_CONTRIBUTION.length);
        el.introSummaryLine.textContent = t.introSummaryLine(FORMAT_COUNTS, CATEGORIES.length);
        el.themeToggleBtn.setAttribute('aria-label', state.theme === 'dark' ? t.themeToggleToLight : t.themeToggleToDark);
        el.themeToggleBtn.title = state.theme === 'dark' ? t.themeToggleToLight : t.themeToggleToDark;
        el.themeToggleBtn.setAttribute('aria-pressed', String(state.theme === 'light'));
        el.confirmedOpenChip.innerHTML = t.confirmedOpenChip(CONFIRMED_OPEN_COUNT);
        el.confirmedOpenChip.title = t.confirmedOpenChipTitle;
        el.confirmedOpenChip.setAttribute('aria-pressed', String(state.confirmedOpenOnly));
        el.introSummary.innerHTML = t.introSummary();
        el.introSource.innerHTML = t.introSource(CREDITED_SOURCE_LABELS);
        el.searchInput.placeholder = t.searchPlaceholder;
        el.resetFiltersBtn.innerHTML = `<span aria-hidden="true">✕</span><span class="reset-filters-label">${t.resetFilters}</span>`;
        el.resetFiltersBtn.setAttribute('aria-label', t.resetFilters);
        el.filtersToggleLabel.textContent = t.filtersLabel;
        el.emptyTitle.textContent = t.emptyTitle;
        el.emptyHint.textContent = t.emptyHint;
        el.previewLoadingText.textContent = t.loadingPreview;
        el.modalHint.textContent = t.modalHint;
        el.modalDriveLink.textContent = t.openInDrive;
        el.modalFooterDriveLink.textContent = t.modalFallback;
        el.modalCloseBtn.setAttribute('aria-label', t.closeLabel);
        el.backToTopBtn.setAttribute('aria-label', t.backToTop);
        el.backToTopBtn.title = t.backToTop;
        el.footerCreator.innerHTML = t.footerCreator;
        el.footerSources.innerHTML = t.footerSources(ALL_SOURCE_LABELS_BY_CONTRIBUTION);
        el.footerDisclaimer.innerHTML = t.footerDisclaimer;

        el.langEnBtn.setAttribute('aria-pressed', String(state.lang === 'en'));
        el.langTeBtn.setAttribute('aria-pressed', String(state.lang === 'te'));
        applyTextScale(state.textScale);

        // Sort dropdown
        const prevSort = state.sort;
        el.sortSelect.innerHTML = '';
        Object.entries(t.sortOptions).forEach(([val, label]) => {
          const opt = document.createElement('option');
          opt.value = val;
          opt.textContent = label;
          el.sortSelect.appendChild(opt);
        });
        el.sortSelect.value = prevSort;

        // Format chips (Books & Essays / Music & Audio / Photo Gallery) — a format
        // facet independent of subject category, per library-style classification
        el.formatChips.innerHTML = '';
        const allFormatChip = document.createElement('button');
        allFormatChip.type = 'button';
        allFormatChip.className = 'chip';
        allFormatChip.dataset.format = 'all';
        allFormatChip.textContent = t.allFormats;
        allFormatChip.setAttribute('aria-pressed', String(state.format === 'all'));
        el.formatChips.appendChild(allFormatChip);
        Object.keys(FORMAT_INFO).forEach((key) => {
          const info = FORMAT_INFO[key];
          if (FORMAT_COUNTS[key] === 0) return;
          const chip = document.createElement('button');
          chip.type = 'button';
          chip.className = 'chip';
          chip.dataset.format = key;
          const fmtLabel = state.lang === 'te' ? info.te : info.en;
          chip.innerHTML = `<span aria-hidden="true">${info.icon} </span><span>${fmtLabel} (${FORMAT_COUNTS[key].toLocaleString()})</span>`;
          chip.setAttribute('aria-pressed', String(state.format === key));
          el.formatChips.appendChild(chip);
        });

        // Era chips (Classical & Pre-1950 / Mid-Century / Contemporary) — an
        // orthogonal filter over publication year, independent of subject/format
        el.eraChips.innerHTML = '';
        const allEraChip = document.createElement('button');
        allEraChip.type = 'button';
        allEraChip.className = 'chip';
        allEraChip.dataset.era = 'all';
        allEraChip.textContent = t.allEras;
        allEraChip.setAttribute('aria-pressed', String(state.era === 'all'));
        el.eraChips.appendChild(allEraChip);
        Object.keys(ERA_INFO).forEach((key) => {
          const info = ERA_INFO[key];
          if (ERA_COUNTS[key] === 0) return;
          const chip = document.createElement('button');
          chip.type = 'button';
          chip.className = 'chip';
          chip.dataset.era = key;
          const eraLabel = state.lang === 'te' ? info.te : info.en;
          chip.textContent = `${eraLabel} (${ERA_COUNTS[key].toLocaleString()})`;
          chip.setAttribute('aria-pressed', String(state.era === key));
          el.eraChips.appendChild(chip);
        });

        // One horizontal selector: Spotlight first, then the 11 collection
        // shelves -- a single mechanism instead of a tab choice plus a
        // separate 8-card grid further down the page.
        el.homeSelector.innerHTML = '';
        const spotlightTile = document.createElement('button');
        spotlightTile.type = 'button';
        spotlightTile.id = 'homeSelectorSpotlight';
        spotlightTile.className = 'home-selector-tile';
        spotlightTile.setAttribute('aria-pressed', 'false');
        spotlightTile.innerHTML = `<span class="home-selector-icon" aria-hidden="true">${SPOTLIGHT_SVG}</span><span class="home-selector-label">${t.spotlightHeading}</span>`;
        el.homeSelector.appendChild(spotlightTile);

        CATEGORY_GROUPS.forEach((g) => {
          const tile = document.createElement('button');
          tile.type = 'button';
          tile.className = 'home-selector-tile';
          tile.dataset.cat = `group:${g.id}`;
          tile.dataset.groupId = g.id;
          tile.setAttribute('aria-pressed', 'false');
          const img = document.createElement('img');
          img.className = 'home-selector-art';
          img.src = g.art;
          img.alt = '';
          img.width = 48;
          img.height = 48;
          img.decoding = 'async';
          const label = document.createElement('span');
          label.className = 'home-selector-label';
          label.textContent = state.lang === 'te' ? g.te : g.en;
          tile.append(img, label);
          el.homeSelector.appendChild(tile);
        });

        el.savedChip.innerHTML = `<span aria-hidden="true">★</span><span>${t.savedChip(state.bookmarks.size)}</span>`;
        el.savedChip.setAttribute('aria-pressed', String(state.savedOnly));

        // Update open modal header if a book is currently open
        if (state.activeBook && el.previewDialog.open) {
          updateModalMeta(state.activeBook);
        }
      }

      function applyFilterAndSort(resetPage = true, historyMode = 'replace') {
        const q = state.query.trim().toLowerCase();
        const tokens = q ? q.split(/\s+/).filter(Boolean) : [];
        let catFilter = null;
        let groupFilterSet = null;
        let groupNoSet = null;
        if (state.category !== 'all') {
          if (state.category.startsWith('group:')) {
            const g = GROUP_BY_ID.get(state.category.slice(6));
            if (g) {
              groupFilterSet = g.indexSet;
              groupNoSet = g.noSet;
            }
          } else {
            catFilter = Number(state.category);
          }
        }

        let list = BOOKS.filter((b) => {
          if (state.savedOnly && !state.bookmarks.has(b.no)) return false;
          if (state.confirmedOpenOnly && b.rightsStatus !== 'confirmed-open') return false;
          if (state.format !== 'all' && !FORMAT_INFO[state.format].matches(b.contentFormat)) return false;
          if (state.era !== 'all' && !ERA_INFO[state.era].matches(b.yearNum)) return false;
          if (groupFilterSet !== null && !(groupFilterSet.has(b.catIdx) || groupNoSet.has(b.no))) return false;
          if (catFilter !== null && b.catIdx !== catFilter) return false;
          if (tokens.length > 0) {
            for (let i = 0; i < tokens.length; i++) {
              if (!b.searchBlob.includes(tokens[i])) return false;
            }
          }
          return true;
        });

        const sorted = list.slice();
        const sortLocale = state.lang === 'te' ? 'te' : 'en';
        switch (state.sort) {
          case 'featured':
            sorted.sort((a, b) => (FEATURED_RANK.get(a.no) ?? 99999) - (FEATURED_RANK.get(b.no) ?? 99999));
            break;
          case 'title-asc':
            sorted.sort((a, b) => {
              const ta = state.lang === 'te' ? a.te : a.enDisplay;
              const tb = state.lang === 'te' ? b.te : b.enDisplay;
              return ta.localeCompare(tb, sortLocale) || a.no - b.no;
            });
            break;
          case 'author-asc':
            sorted.sort((a, b) => {
              const aa = state.lang === 'te' ? (a.authorTe || a.authorEn) : (a.authorEn || a.authorTe);
              const ab = state.lang === 'te' ? (b.authorTe || b.authorEn) : (b.authorEn || b.authorTe);
              if (aa && ab) return aa.localeCompare(ab, sortLocale) || a.enDisplay.localeCompare(b.enDisplay, 'en');
              if (aa) return -1;
              if (ab) return 1;
              return a.enDisplay.localeCompare(b.enDisplay, 'en');
            });
            break;
          case 'year-desc':
            sorted.sort((a, b) => {
              if (a.yearNum && b.yearNum) return b.yearNum - a.yearNum || a.no - b.no;
              if (a.yearNum) return -1;
              if (b.yearNum) return 1;
              return (FEATURED_RANK.get(a.no) ?? 99999) - (FEATURED_RANK.get(b.no) ?? 99999);
            });
            break;
          case 'year-asc':
            sorted.sort((a, b) => {
              if (a.yearNum && b.yearNum) return a.yearNum - b.yearNum || a.no - b.no;
              if (a.yearNum) return -1;
              if (b.yearNum) return 1;
              return (FEATURED_RANK.get(a.no) ?? 99999) - (FEATURED_RANK.get(b.no) ?? 99999);
            });
            break;
        }

        state.filtered = sorted;
        if (resetPage) state.visibleCount = PAGE_SIZE;
        renderBooks();
        syncUrl(historyMode);
      }

      function createBookCard(book, index, opts) {
        const t = STRINGS[state.lang];
        const spotlightReason = opts && opts.spotlightReason;
        const card = document.createElement('article');
        // Only defer cards strictly below initial viewport fold (index >= 12)
        card.className = index >= 12 ? 'book-card deferred-card' : 'book-card';

        const primaryTitle = book.te;
        const secondaryTitle = book.enDisplay;
        const accessibleTitle = state.lang === 'te' ? book.te : `${book.enDisplay} (${book.te})`;
        const driveViewUrl = `https://drive.google.com/file/d/${book.driveId}/view`;

        // Miniature category-themed book cover (click opens preview)
        const catObj = CATEGORIES[book.catIdx];
        const [cStart, cEnd, iconKey] = CATEGORY_COVER_THEMES[catObj.en] || ['#9e3218', '#6e1e0d', 'book'];
        const coverBtn = document.createElement('button');
        coverBtn.type = 'button';
        coverBtn.className = 'book-cover';
        coverBtn.dataset.previewNo = String(book.no);
        coverBtn.style.setProperty('--cover-start', cStart);
        coverBtn.style.setProperty('--cover-end', cEnd);
        coverBtn.setAttribute('aria-label', t.readAria(accessibleTitle, book.contentFormat));
        coverBtn.title = t.readAria(accessibleTitle, book.contentFormat);

        const coverIcon = document.createElement('span');
        coverIcon.className = 'cover-icon';
        coverIcon.setAttribute('aria-hidden', 'true');
        coverIcon.innerHTML = COVER_ICONS[iconKey] || COVER_ICONS.book;

        const coverTitle = document.createElement('span');
        coverTitle.className = 'cover-title';
        coverTitle.setAttribute('aria-hidden', 'true');
        coverTitle.textContent = book.te;

        const coverRule = document.createElement('span');
        coverRule.className = 'cover-rule';
        coverRule.setAttribute('aria-hidden', 'true');

        coverBtn.append(coverIcon, coverTitle, coverRule);

        const realCoverSrc = REAL_COVERS[String(book.no)];
        if (realCoverSrc) {
          coverBtn.classList.add('has-real-cover');
          const img = document.createElement('img');
          img.className = 'cover-img';
          img.src = realCoverSrc;
          img.alt = '';
          img.loading = 'lazy';
          img.decoding = 'async';
          img.addEventListener('error', () => {
            img.remove();
            coverBtn.classList.remove('has-real-cover');
          });
          coverBtn.append(img);
        }

        const content = document.createElement('div');
        content.className = 'card-content';

        const top = document.createElement('div');
        top.className = 'card-top';

        const catBtn = document.createElement('button');
        catBtn.type = 'button';
        catBtn.className = 'cat-badge';
        catBtn.dataset.catFilter = String(book.catIdx);
        catBtn.textContent = catShortLabel(book.catIdx);
        catBtn.title = catLabel(book.catIdx);

        const isSaved = state.bookmarks.has(book.no);
        const bmBtn = document.createElement('button');
        bmBtn.type = 'button';
        bmBtn.className = 'btn-icon btn-bookmark';
        bmBtn.dataset.bookmarkNo = String(book.no);
        bmBtn.setAttribute('aria-pressed', String(isSaved));
        bmBtn.setAttribute('aria-label', `${t.saveBook}: ${accessibleTitle}`);
        bmBtn.title = isSaved ? t.savedBook : t.saveBook;
        bmBtn.innerHTML = BOOKMARK_SVG;

        // Everything right of the category badge lives in one fixed-gap group so
        // justify-content:space-between on .card-top always has exactly two
        // children -- otherwise an extra format/spotlight badge becomes a third
        // flex item and space-between spreads it away from the bookmark button,
        // pulling the bookmark off the right edge toward the middle.
        const topRight = document.createElement('div');
        topRight.className = 'card-top-right';

        if (book.contentFormat === 'essay' || book.contentFormat === 'audio' || book.contentFormat === 'photo') {
          const fmtBadge = document.createElement('span');
          fmtBadge.className = `format-badge format-badge-${book.contentFormat}`;
          const fmtLabel = { essay: t.formatEssay, audio: t.formatAudio, photo: t.formatPhoto }[book.contentFormat];
          fmtBadge.textContent = fmtLabel;
          topRight.append(fmtBadge);
        }
        if (book.spotlighted || spotlightReason) {
          const spotBlurb = spotlightReason || getSpotlightBlurb(book, state.lang);
          const spotBadge = document.createElement('span');
          spotBadge.className = 'spotlight-badge';
          spotBadge.setAttribute('aria-label', spotBlurb || t.spotlightBadgeAria);
          spotBadge.title = spotBlurb || t.spotlightBadgeAria;
          spotBadge.innerHTML = SPOTLIGHT_SVG;
          topRight.append(spotBadge);
        }
        topRight.append(bmBtn);

        top.append(catBtn, topRight);
        const showsFormatOverlay = book.contentFormat === 'essay' || book.contentFormat === 'photo' || book.contentFormat === 'audio';
        if (showsFormatOverlay) {
          const formatOverlay = document.createElement('span');
          formatOverlay.className = 'cover-format-overlay';
          formatOverlay.setAttribute('aria-hidden', 'true');
          formatOverlay.innerHTML = FORMAT_OVERLAY_ICONS[book.contentFormat];
          coverBtn.append(formatOverlay);
        }

        const titles = document.createElement('div');
        titles.className = 'card-titles';

        const h2 = document.createElement('h2');
        h2.className = 'title-primary';
        h2.lang = 'te';
        h2.textContent = primaryTitle;

        const pSub = document.createElement('p');
        pSub.className = 'title-secondary';
        pSub.lang = 'en';
        pSub.textContent = secondaryTitle;

        titles.append(h2, pSub);

        const authorIsTe = state.lang === 'te' ? Boolean(book.authorTe) : !book.authorEn;
        const authorText = state.lang === 'te' ? (book.authorTe || book.authorEn) : (book.authorEn || book.authorTe);
        if (authorText || book.year) {
          const authRow = document.createElement('div');
          authRow.className = 'book-author-row';
          if (authorText) {
            const authBtn = document.createElement('button');
            authBtn.type = 'button';
            authBtn.className = 'book-author-btn';
            authBtn.lang = authorIsTe ? 'te' : 'en';
            authBtn.dataset.authorQuery = extractAuthorQuery(authorText);
            // A plain name on its own line can be mistaken for another title variant,
            // especially when the title itself is a person's name (e.g. a biography) —
            // a small "by"/"రచన:" prefix removes the ambiguity without reading clinically.
            const prefixSpan = document.createElement('span');
            prefixSpan.className = 'book-author-prefix';
            prefixSpan.textContent = state.lang === 'te' ? `${t.authorPrefix}: ` : `${t.authorPrefix} `;
            const nameSpan = document.createElement('span');
            nameSpan.textContent = authorText;
            authBtn.append(prefixSpan, nameSpan);
            authBtn.setAttribute('aria-label', t.filterByAuthor(authorText));
            authBtn.title = t.filterByAuthor(authorText);
            authRow.append(authBtn);
          }
          if (book.year) {
            const yrSpan = document.createElement('span');
            yrSpan.className = 'book-year';
            yrSpan.textContent = authorText ? `· ${book.year}` : book.year;
            authRow.append(yrSpan);
          }
          titles.append(authRow);
        }

        const descIsTe = state.lang === 'te' ? Boolean(book.descTe) : !book.descEn;
        const descText = state.lang === 'te' ? (book.descTe || book.descEn) : (book.descEn || book.descTe);
        if (descText) {
          const descWrap = document.createElement('div');
          descWrap.className = 'book-desc-wrap';
          const pDesc = document.createElement('p');
          pDesc.className = 'book-desc';
          pDesc.lang = descIsTe ? 'te' : 'en';
          pDesc.textContent = descText;
          descWrap.append(pDesc);
          if (descText.length > 135) {
            const moreBtn = document.createElement('button');
            moreBtn.type = 'button';
            moreBtn.className = 'btn-desc-toggle';
            moreBtn.dataset.descToggle = '1';
            moreBtn.setAttribute('aria-expanded', 'false');
            moreBtn.textContent = t.moreDesc;
            descWrap.append(moreBtn);
          }
          titles.append(descWrap);
        }

        const footer = document.createElement('div');
        footer.className = 'card-footer';

        const stats = document.createElement('div');
        stats.className = 'book-stats';
        // Page count is shown whenever we actually have it, regardless of source --
        // Internet Archive (DLI) and StoryWeaver both carry real page counts for
        // external books. File size is a downloadable-file concept, not something
        // that applies to a page on someone else's site, so it never appears here;
        // for Free Gurukul's own hosted PDFs it's shown in the preview modal instead.
        stats.innerHTML = sourceBadgeHtml(book.sourceType === 'external' ? book.sourceLabel : 'Free Gurukul') +
          (book.pages
            ? `<span class="stat-item"><svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"/></svg>${t.pagesLabel(book.pages)}</span>`
            : '');

        // Own flex-wrap row, separate from .card-top -- see the comment on
        // .card-badges: never add these as siblings of the bookmark button.
        const badgesHtml = rightsProvBadgesHtml(book);
        let badges = null;
        if (badgesHtml) {
          badges = document.createElement('div');
          badges.className = 'card-badges';
          badges.innerHTML = badgesHtml;
        }

        const actions = document.createElement('div');
        actions.className = 'card-actions';

        const readBtn = document.createElement('button');
        readBtn.type = 'button';
        readBtn.className = 'btn-read';
        readBtn.dataset.previewNo = String(book.no);
        readBtn.setAttribute('aria-label', t.readAria(accessibleTitle, book.contentFormat));
        readBtn.innerHTML = `${ACTION_ICONS[book.contentFormat] || ACTION_ICONS.book}${t.readBtn(book.contentFormat)}`;

        const shareBtn = document.createElement('button');
        shareBtn.type = 'button';
        shareBtn.className = 'btn-icon btn-share-card';
        shareBtn.dataset.shareNo = String(book.no);
        shareBtn.setAttribute('aria-label', `${t.copyLink}: ${accessibleTitle}`);
        shareBtn.title = t.copyLinkTitle;
        shareBtn.innerHTML = SHARE_SVG;

        const askAiBtn = document.createElement('a');
        askAiBtn.className = 'btn-icon btn-ask-ai';
        askAiBtn.href = askAiUrl(book);
        askAiBtn.target = '_blank';
        askAiBtn.rel = 'noopener noreferrer';
        askAiBtn.setAttribute('aria-label', `${t.askAiLabel}: ${accessibleTitle}`);
        askAiBtn.title = t.askAiTitle(accessibleTitle);
        askAiBtn.innerHTML = ASK_AI_SVG;

        actions.append(readBtn, askAiBtn, shareBtn);
        footer.append(actions);
        content.append(top, titles, stats);
        if (badges) content.append(badges);

        const body = document.createElement('div');
        body.className = 'card-body';
        body.append(coverBtn, content);

        card.append(body, footer);
        return card;
      }

      function renderBooks() {
        const t = STRINGS[state.lang];
        const totalFiltered = state.filtered.length;
        const shown = Math.min(state.visibleCount, totalFiltered);

        el.resultsCount.innerHTML = t.showingCount(shown, totalFiltered, BOOKS.length);
        const hasFilters = state.savedOnly || state.confirmedOpenOnly || state.query.trim() !== '' || state.category !== 'all'
          || state.format !== 'all' || state.era !== 'all';
        el.resetFiltersBtn.classList.toggle('visible', hasFilters);
        el.clearSearchBtn.classList.toggle('visible', state.query !== '');

        // Badge counts the facets tucked inside the Filters panel -- Format and
        // Era now that category lives in the selector and Saved/Reset live
        // outside the panel entirely.
        const activeFilterCount = (state.format !== 'all' ? 1 : 0) + (state.era !== 'all' ? 1 : 0);
        el.filtersActiveBadge.hidden = activeFilterCount === 0;
        el.filtersActiveBadge.textContent = String(activeFilterCount);
        el.filtersToggleBtn.setAttribute(
          'aria-label',
          activeFilterCount > 0 ? `${t.filtersLabel} (${activeFilterCount})` : t.filtersLabel,
        );

        // Sync saved toggle label/pressed state
        el.savedChip.innerHTML = `<span aria-hidden="true">★</span><span>${t.savedChip(state.bookmarks.size)}</span>`;
        el.savedChip.setAttribute('aria-pressed', String(state.savedOnly));
        el.confirmedOpenChip.setAttribute('aria-pressed', String(state.confirmedOpenOnly));
        const activeChildGroupId =
          !state.savedOnly && state.category !== 'all' && !state.category.startsWith('group:')
            ? CAT_TO_GROUP.get(Number(state.category))
            : null;
        const activeGroupId =
          !state.savedOnly && state.category.startsWith('group:')
            ? state.category.slice(6)
            : activeChildGroupId;
        el.formatChips.querySelectorAll('.chip[data-format]').forEach((chip) => {
          chip.setAttribute('aria-pressed', String(chip.dataset.format === state.format));
        });
        el.eraChips.querySelectorAll('.chip[data-era]').forEach((chip) => {
          chip.setAttribute('aria-pressed', String(chip.dataset.era === state.era));
        });

        // One selector, one active choice: Spotlight when no shelf is picked
        // and Saved isn't active, else the matching shelf tile -- never more
        // than one pressed at a time.
        const spotlightTileEl = document.getElementById('homeSelectorSpotlight');
        if (spotlightTileEl) spotlightTileEl.setAttribute('aria-pressed', String(!activeGroupId && !state.savedOnly));
        el.homeSelector.querySelectorAll('.home-selector-tile[data-group-id]').forEach((tile) => {
          tile.setAttribute('aria-pressed', String(Boolean(activeGroupId && tile.dataset.groupId === activeGroupId)));
        });

        // Picking a shelf swaps the curated Spotlight strip for that shelf's
        // sub-category chips -- one active choice from the merged selector.
        // While Spotlight itself is active, the full "Showing 60 of 11,942"
        // grid below has nothing to do with what was just picked, so it stays
        // hidden rather than dangling an unrelated, unfiltered catalog dump
        // under a curated view; picking a shelf narrows that same grid to
        // just its own items instead of hiding it.
        // The selector row itself (Spotlight / shelves / Saved) stays visible
        // whenever there's no search, even while viewing Saved -- it's the
        // nav bar for leaving Saved, not just a way into it.
        const showSelector = state.query.trim() === '';
        const showCollections = !state.savedOnly && showSelector;
        el.homeSection.hidden = !showSelector;
        el.spotlightSection.hidden = !showCollections || Boolean(activeGroupId);
        el.collectionsSection.hidden = !showCollections || !activeGroupId;
        el.mainGridSection.hidden = showCollections && !activeGroupId;
        renderSpotlightSection();

        // Render 1-click sub-category pills directly BELOW the home selector
        // Rebuilding destroys and recreates every chip, which would otherwise
        // silently drop keyboard focus on each click -- restore it afterward.
        const subChipsHadFocus = document.activeElement && el.subChips.contains(document.activeElement);
        el.subChips.innerHTML = '';
        if (activeGroupId && GROUP_BY_ID.has(activeGroupId)) {
          const g = GROUP_BY_ID.get(activeGroupId);
          const groupName = state.lang === 'te' ? g.te : g.en;
          const allSub = document.createElement('button');
          allSub.type = 'button';
          allSub.className = 'chip';
          allSub.dataset.cat = `group:${g.id}`;
          allSub.textContent = t.allInGroup(groupName, g.count);
          allSub.setAttribute('aria-pressed', String(state.category === `group:${g.id}`));
          el.subChips.appendChild(allSub);

          const locale = state.lang === 'te' ? 'te' : 'en';
          g.indices
            .slice()
            .sort((a, b) => {
              const na = state.lang === 'te' ? CATEGORIES[a].te : CATEGORIES[a].en;
              const nb = state.lang === 'te' ? CATEGORIES[b].te : CATEGORIES[b].en;
              return na.localeCompare(nb, locale);
            })
            .forEach((idx) => {
              const c = CATEGORIES[idx];
              const [catStart, , catIconKey] = CATEGORY_COVER_THEMES[c.en] || ['#a63a17', '#6e200b', 'book'];
              const subBtn = document.createElement('button');
              subBtn.type = 'button';
              subBtn.className = 'chip';
              subBtn.dataset.cat = String(idx);
              subBtn.style.setProperty('--cat-color', catStart);
              subBtn.setAttribute('aria-pressed', String(state.category === String(idx)));
              const iconSpan = document.createElement('span');
              iconSpan.className = 'sub-chip-icon';
              iconSpan.setAttribute('aria-hidden', 'true');
              iconSpan.innerHTML = COVER_ICONS[catIconKey] || COVER_ICONS.book;
              const labelSpan = document.createElement('span');
              labelSpan.textContent = state.lang === 'te' ? `${c.te} (${c.count})` : `${c.en} (${c.count})`;
              subBtn.append(iconSpan, labelSpan);
              el.subChips.appendChild(subBtn);
            });
          el.subChips.hidden = false;
          if (subChipsHadFocus) {
            const activeChip = el.subChips.querySelector('.chip[aria-pressed="true"]') || el.subChips.firstElementChild;
            if (activeChip) activeChip.focus();
          }
        } else {
          el.subChips.hidden = true;
          if (subChipsHadFocus) {
            const spotlightTileFocus = document.getElementById('homeSelectorSpotlight');
            if (spotlightTileFocus) spotlightTileFocus.focus();
          }
        }

        // Render 1-sentence bilingual orientation note when a specific sub-category is selected
        if (
          showCollections &&
          state.category !== 'all' &&
          !state.category.startsWith('group:')
        ) {
          const c = CATEGORIES[Number(state.category)];
          const blurb = c ? CATEGORY_BLURBS[c.en] : null;
          if (c && blurb) {
            const [catStart, , catIconKey] = CATEGORY_COVER_THEMES[c.en] || ['#a63a17', '#6e200b', 'book'];
            el.categoryNote.style.setProperty('--cat-color', catStart);
            el.categoryNote.innerHTML = '';

            const iconBox = document.createElement('span');
            iconBox.className = 'category-note-icon';
            iconBox.setAttribute('aria-hidden', 'true');
            iconBox.innerHTML = COVER_ICONS[catIconKey] || COVER_ICONS.book;

            const body = document.createElement('div');
            body.className = 'category-note-body';

            const titleEl = document.createElement('p');
            titleEl.className = 'category-note-title';
            if (state.lang === 'te') {
              const sTe = document.createElement('span');
              sTe.lang = 'te';
              sTe.textContent = c.te;
              const sEn = document.createElement('span');
              sEn.lang = 'en';
              sEn.style.color = 'var(--text-soft)';
              sEn.style.fontWeight = '500';
              sEn.textContent = ` · ${c.en}`;
              titleEl.append(sTe, sEn);
            } else {
              const sEn = document.createElement('span');
              sEn.lang = 'en';
              sEn.textContent = c.en;
              const sTe = document.createElement('span');
              sTe.lang = 'te';
              sTe.style.color = 'var(--text-soft)';
              sTe.style.fontWeight = '500';
              sTe.textContent = ` · ${c.te}`;
              titleEl.append(sEn, sTe);
            }

            const textEl = document.createElement('p');
            textEl.className = 'category-note-text';
            textEl.lang = state.lang;
            textEl.textContent = state.lang === 'te' ? blurb[1] : blurb[0];

            body.append(titleEl, textEl);
            el.categoryNote.append(iconBox, body);
            el.categoryNote.hidden = false;
          } else {
            el.categoryNote.hidden = true;
          }
        } else {
          el.categoryNote.hidden = true;
        }

        el.booksGrid.innerHTML = '';
        if (totalFiltered === 0) {
          const isEmptySaved = state.savedOnly && state.bookmarks.size === 0 && !state.query.trim() && state.category === 'all';
          el.emptyTitle.textContent = isEmptySaved ? t.emptySavedTitle : t.emptyTitle;
          el.emptyHint.textContent = isEmptySaved ? t.emptySavedHint : t.emptyHint;
          el.emptyState.hidden = false;
          el.loadMoreWrap.hidden = true;
          return;
        }

        el.emptyState.hidden = true;
        const frag = document.createDocumentFragment();
        for (let i = 0; i < shown; i++) {
          frag.appendChild(createBookCard(state.filtered[i], i));
        }
        el.booksGrid.appendChild(frag);

        const remaining = totalFiltered - shown;
        if (remaining > 0) {
          el.loadMoreWrap.hidden = false;
          el.loadMoreBtn.textContent = t.loadMore(remaining);
        } else {
          el.loadMoreWrap.hidden = true;
        }
      }

      function updateModalMeta(book) {
        const t = STRINGS[state.lang];
        const isExternal = book.sourceType === 'external';
        const driveViewUrl = isExternal ? book.externalUrl : `https://drive.google.com/file/d/${book.driveId}/view`;
        el.previewTitle.innerHTML = '';
        const spanTe = document.createElement('span');
        spanTe.lang = 'te';
        spanTe.textContent = book.te;
        const spanSep = document.createTextNode(' — ');
        const spanEn = document.createElement('span');
        spanEn.lang = 'en';
        spanEn.textContent = book.enDisplay;
        el.previewTitle.append(spanTe, spanSep, spanEn);

        const authorText = state.lang === 'te' ? (book.authorTe || book.authorEn) : (book.authorEn || book.authorTe);
        const metaParts = [
          catShortLabel(book.catIdx),
          ...(authorText ? [book.year ? `${authorText} (${book.year})` : authorText] : book.year ? [book.year] : []),
          ...(book.publisherEn ? [book.publisherEn] : []),
          ...(isExternal ? [book.sourceLabel] : []),
          // Page count shows whenever we have it, regardless of source (Internet
          // Archive (DLI) and StoryWeaver carry real page counts for external
          // books too). File size only applies to Free Gurukul's own hosted PDFs --
          // it's not a meaningful concept for a page on someone else's site.
          ...(book.pages ? [t.pagesLabel(book.pages)] : []),
          ...(!isExternal ? [t.sizeLabel(book.sizeMb)] : []),
        ];
        el.previewMeta.textContent = metaParts.join('  •  ');
        const modalBadgesHtml = rightsProvBadgesHtml(book);
        el.previewBadges.innerHTML = modalBadgesHtml;
        el.previewBadges.hidden = !modalBadgesHtml;
        const descIsTe = state.lang === 'te' ? Boolean(book.descTe) : !book.descEn;
        const descText = state.lang === 'te' ? (book.descTe || book.descEn) : (book.descEn || book.descTe);
        if (descText) {
          el.previewDesc.lang = descIsTe ? 'te' : 'en';
          el.previewDesc.textContent = descText;
          el.previewDesc.hidden = false;
        } else {
          el.previewDesc.textContent = '';
          el.previewDesc.hidden = true;
        }
        if (el.previewIframe) {
          el.previewIframe.title = t.previewIframeTitle(state.lang === 'te' ? book.te : book.enDisplay);
        }
        // When a book is hosted by more than one equally-valid source, don't let
        // whichever one happens to be in externalUrl read as "the" source and the
        // rest as afterthoughts -- show every source as an equally-weighted button
        // and skip naming any one of them in the header/footer shortcut links.
        const allSources = isExternal
          ? [{ url: book.externalUrl, label: book.sourceLabel }, ...(book.altSources || [])]
          : [];
        const hasMultipleSources = allSources.length > 1;

        if (isExternal) {
          el.previewSpinner.style.display = 'none';
          el.previewLoadingText.textContent = '';
          el.previewExternalHint.querySelectorAll('a, div').forEach((node) => node.remove());
          el.previewExternalHint.textContent = '';
          if (hasMultipleSources) {
            const label = document.createElement('span');
            label.textContent = t.chooseSourceLabel;
            const row = document.createElement('div');
            row.className = 'modal-source-row';
            allSources.forEach((src) => {
              const a = document.createElement('a');
              a.href = src.url;
              a.target = '_blank';
              a.rel = 'noopener noreferrer';
              a.innerHTML = `${sourceIconHtml(src.label)}${src.label} ↗`;
              row.appendChild(a);
            });
            el.previewExternalHint.append(label, row);
          } else {
            el.previewExternalHint.textContent = `${t.noPreviewAvailable(book.sourceLabel)} `;
            const link = document.createElement('a');
            link.href = book.externalUrl;
            link.target = '_blank';
            link.rel = 'noopener noreferrer';
            link.textContent = t.openExternal(book.sourceLabel);
            el.previewExternalHint.appendChild(link);
          }
          el.previewExternalHint.hidden = false;
          el.modalHint.textContent = hasMultipleSources ? t.modalHintExternalMulti : t.modalHintExternal;
        } else {
          el.previewSpinner.style.display = '';
          el.previewLoadingText.textContent = t.loadingPreview;
          el.previewExternalHint.hidden = true;
          el.previewExternalHint.textContent = '';
          el.modalHint.textContent = t.modalHint;
        }
        el.modalDriveLink.href = driveViewUrl;
        el.modalFooterDriveLink.href = driveViewUrl;
        if (hasMultipleSources) {
          // The unified row above already covers every source equally --
          // a single-source header/footer shortcut would undo that parity.
          el.modalDriveLink.style.display = 'none';
          el.modalFooterDriveLink.style.display = 'none';
        } else {
          el.modalDriveLink.style.display = '';
          el.modalFooterDriveLink.style.display = '';
          if (isExternal) {
            el.modalDriveLink.innerHTML = `${sourceIconHtml(book.sourceLabel)}${t.openExternal(book.sourceLabel)}`;
            el.modalFooterDriveLink.innerHTML = `${sourceIconHtml(book.sourceLabel)}${t.modalFallbackExternal(book.sourceLabel, book.contentFormat)}`;
          } else {
            el.modalDriveLink.textContent = t.openInDrive;
            el.modalFooterDriveLink.textContent = t.modalFallback;
          }
        }

        el.modalAltSources.querySelectorAll('a').forEach((a) => a.remove());
        if (!hasMultipleSources && book.altSources && book.altSources.length) {
          // Only reachable for a non-external (Drive-hosted) book with alt sources --
          // no such book exists today, but keep this path working if one ever does,
          // since the in-browser Drive preview is a genuine reader benefit that
          // justifies keeping it as the default pane while still listing alternates.
          el.modalAltSourcesLabel.textContent = t.altSourcesLabel;
          book.altSources.forEach((src) => {
            const a = document.createElement('a');
            a.className = 'btn-alt-source';
            a.href = src.url;
            a.target = '_blank';
            a.rel = 'noopener noreferrer';
            a.innerHTML = `${sourceIconHtml(src.label)}${src.label} ↗`;
            el.modalAltSources.appendChild(a);
          });
          el.modalAltSources.hidden = false;
        } else {
          el.modalAltSources.hidden = true;
        }

        // Format-aware inline viewer: a real <audio>/<img> preview for audio/photo
        // items whose source page has no modern player of its own, instead of the
        // generic "no in-browser preview" hint. Still links out via the buttons above.
        const hasInlineMedia = (book.contentFormat === 'audio' || book.contentFormat === 'photo') && book.mediaUrl;
        el.previewMedia.innerHTML = '';
        if (hasInlineMedia) {
          el.previewExternalHint.hidden = true;
          if (book.contentFormat === 'audio') {
            const audio = document.createElement('audio');
            audio.controls = true;
            audio.src = book.mediaUrl;
            audio.className = 'preview-audio';
            el.previewMedia.append(audio);
            el.modalHint.textContent = t.modalHintAudio(book.sourceLabel);
          } else {
            const img = document.createElement('img');
            img.src = book.mediaUrl;
            img.alt = state.lang === 'te' ? book.te : book.enDisplay;
            img.className = 'preview-photo';
            el.previewMedia.append(img);
            el.modalHint.textContent = t.modalHintPhoto(book.sourceLabel);
          }
          el.previewMedia.hidden = false;
        } else {
          el.previewMedia.hidden = true;
        }

        const isSaved = state.bookmarks.has(book.no);
        el.modalBookmarkBtn.setAttribute('aria-pressed', String(isSaved));
        el.modalBookmarkBtn.innerHTML = `${BOOKMARK_SVG}<span>${isSaved ? t.savedShort : t.saveShort}</span>`;
        el.modalBookmarkBtn.title = isSaved ? t.savedBook : t.saveBook;

        el.modalShareBtn.classList.remove('copied');
        el.modalShareBtn.innerHTML = `${SHARE_SVG}<span>${t.copyLink}</span>`;
        el.modalShareBtn.title = t.copyLinkTitle;
      }

      const BOOK_BY_NO = new Map(BOOKS.map((b) => [b.no, b]));

      function toggleBookmark(bookNo) {
        const t = STRINGS[state.lang];
        const book = BOOK_BY_NO.get(bookNo);
        const label = book ? (state.lang === 'te' ? book.te : book.enDisplay) : '';
        const adding = !state.bookmarks.has(bookNo);
        if (adding) {
          state.bookmarks.add(bookNo);
          showToast(t.toastSaved(label));
        } else {
          state.bookmarks.delete(bookNo);
          showToast(t.toastRemoved(label));
        }
        persistBookmarks();

        // Update saved toggle count
        el.savedChip.innerHTML = `<span aria-hidden="true">★</span><span>${t.savedChip(state.bookmarks.size)}</span>`;

        // Update modal bookmark button if open for this book
        if (state.activeBook && state.activeBook.no === bookNo && el.previewDialog.open) {
          updateModalMeta(state.activeBook);
        }

        // If viewing Reading List, re-filter immediately; otherwise just update matching card button
        if (state.savedOnly) {
          applyFilterAndSort(false);
        } else {
          const cardBtn = el.booksGrid.querySelector(`[data-bookmark-no="${bookNo}"]`);
          if (cardBtn) {
            cardBtn.setAttribute('aria-pressed', String(adding));
            cardBtn.title = adding ? t.savedBook : t.saveBook;
          }
        }
      }

      async function handleCopyBookLink(bookNo, triggerBtn, isModalBtn = false) {
        const t = STRINGS[state.lang];
        const book = BOOK_BY_NO.get(bookNo);
        const label = book ? (state.lang === 'te' ? book.te : book.enDisplay) : '';
        const url = buildBookShareUrl(bookNo);
        await copyTextToClipboard(url);
        showToast(t.toastCopied(label));
        if (triggerBtn) {
          triggerBtn.classList.add('copied');
          triggerBtn.innerHTML = isModalBtn ? `${CHECK_SVG}<span>${t.copiedShort}</span>` : CHECK_SVG;
          setTimeout(() => {
            triggerBtn.classList.remove('copied');
            triggerBtn.innerHTML = isModalBtn ? `${SHARE_SVG}<span>${t.copyLink}</span>` : SHARE_SVG;
          }, 1800);
        }
      }

      // iOS Safari's cross-site-tracking protections can make the Google Drive
      // preview iframe load "successfully" (so it fires its own load event and
      // the spinner clears) while rendering nothing usable inside. We can't see
      // into the cross-origin iframe to detect that directly, so instead we
      // surface the "open directly in Drive" fallback much sooner on iOS Safari,
      // rather than waiting for a failure signal that may never come.
      function isIOSSafari() {
        const ua = navigator.userAgent || '';
        const isIOSDevice =
          /iPad|iPhone|iPod/.test(ua) ||
          (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);
        const isWebKit = /WebKit/.test(ua);
        const isOtherIOSBrowser = /CriOS|FxiOS|EdgiOS|OPiOS/.test(ua);
        return isIOSDevice && isWebKit && !isOtherIOSBrowser;
      }

      let previewSlowTimer = null;

      function clearSlowPreviewHint() {
        clearTimeout(previewSlowTimer);
        previewSlowTimer = null;
        el.previewSlowHint.hidden = true;
        el.previewSlowHint.textContent = '';
      }

      function clearPreviewIframe() {
        clearSlowPreviewHint();
        if (el.previewIframe && el.previewIframe.parentNode) {
          el.previewIframe.remove();
        }
        el.previewIframe = null;
      }

      function mountPreviewIframe(src, title) {
        clearPreviewIframe();
        const iframe = document.createElement('iframe');
        iframe.id = 'previewIframe';
        iframe.className = 'preview-iframe';
        iframe.title = title;
        iframe.allow = 'autoplay';
        iframe.referrerPolicy = 'no-referrer';
        iframe.addEventListener('load', () => {
          el.previewLoading.classList.add('hidden');
          // On iOS Safari, don't cancel the pending hint on load — Drive's
          // embed can fire load there while still rendering blank, so the
          // hint needs to survive a "successful" load to actually show up.
          if (!isIOSSafari()) clearSlowPreviewHint();
        });
        iframe.src = src;
        el.previewLoading.parentNode.appendChild(iframe);
        el.previewIframe = iframe;
      }

      // For large files, Google Drive's preview can stall noticeably; nudge
      // the user toward "Open in Drive" instead of leaving a bare spinner.
      function scheduleSlowPreviewHint(book) {
        const sizeMb = book.sizeMb;
        const onIOSSafari = isIOSSafari();
        const delay = onIOSSafari ? 2500 : (sizeMb && sizeMb > 50 ? 1500 : 6000);
        previewSlowTimer = setTimeout(() => {
          // Normally, once the iframe's own load event clears the spinner we
          // assume the preview worked and skip the hint. On iOS Safari we show
          // it regardless — a "successful" load there can still render blank
          // (cross-site cookie restrictions), a failure this page can't detect
          // from the parent frame, so the fallback needs to appear proactively.
          if (!onIOSSafari && el.previewLoading.classList.contains('hidden')) return;
          const t = STRINGS[state.lang];
          el.previewSlowHint.textContent = `${onIOSSafari ? t.iosPreviewHint : t.slowPreviewHint(sizeMb)} `;
          const link = document.createElement('a');
          link.href = `https://drive.google.com/file/d/${book.driveId}/view`;
          link.target = '_blank';
          link.rel = 'noopener noreferrer';
          link.textContent = t.openInDrive;
          el.previewSlowHint.appendChild(link);
          el.previewSlowHint.hidden = false;
        }, delay);
      }

      function openPreview(book, pushHistory = true) {
        state.activeBook = book;
        updateModalMeta(book);
        const hasInlineMedia = (book.contentFormat === 'audio' || book.contentFormat === 'photo') && book.mediaUrl;
        if (hasInlineMedia) {
          el.previewLoading.classList.add('hidden');
          clearPreviewIframe();
        } else {
          el.previewLoading.classList.remove('hidden');
          if (book.sourceType === 'external') {
            clearPreviewIframe();
          } else {
            const t = STRINGS[state.lang];
            const iframeTitle = t.previewIframeTitle(state.lang === 'te' ? book.te : book.enDisplay);
            mountPreviewIframe(`https://drive.google.com/file/d/${book.driveId}/preview`, iframeTitle);
            scheduleSlowPreviewHint(book);
          }
        }
        if (!el.previewDialog.open) {
          el.previewDialog.showModal();
        }
        if (pushHistory && !isRestoringHistory) {
          modalPushedHistory = true;
          syncUrl('push');
        } else {
          modalPushedHistory = false;
        }
      }

      // Event Listeners
      el.previewDialog.addEventListener('close', () => {
        el.previewDialog.returnValue = '';
        clearPreviewIframe();
        el.previewMedia.innerHTML = '';
        el.previewMedia.hidden = true;
        state.activeBook = null;
        if (closingFromHistory || isRestoringHistory) {
          closingFromHistory = false;
          modalPushedHistory = false;
          return;
        }
        if (modalPushedHistory) {
          modalPushedHistory = false;
          history.back();
        } else {
          syncUrl('replace');
        }
      });

      el.modalBookmarkBtn.addEventListener('click', () => {
        if (state.activeBook) toggleBookmark(state.activeBook.no);
      });

      el.modalShareBtn.addEventListener('click', () => {
        if (state.activeBook) handleCopyBookLink(state.activeBook.no, el.modalShareBtn, true);
      });

      // Safari fallback for <dialog closedby="any"> light-dismiss (per Modern Web Guidance)
      if (!('closedBy' in HTMLDialogElement.prototype)) {
        const isOutside = (e, dialog) => {
          const r = dialog.getBoundingClientRect();
          return e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom;
        };
        let pressedOutside = false;
        el.previewDialog.addEventListener('pointerdown', (e) => {
          pressedOutside = isOutside(e, el.previewDialog);
        });
        el.previewDialog.addEventListener('pointerup', (e) => {
          if (pressedOutside && isOutside(e, el.previewDialog)) {
            el.previewDialog.close();
          }
        });
      }

      // Delegated clicks on book cards (Read Now, Bookmark, Copy Link, Category badge, Author, Expand desc).
      // Shared between #booksGrid and #spotlightGrid — both render cards via createBookCard().
      function handleGridClick(e) {
        const descToggle = e.target.closest('[data-desc-toggle]');
        if (descToggle) {
          const t = STRINGS[state.lang];
          const pDesc = descToggle.previousElementSibling;
          if (pDesc) {
            const expanded = pDesc.classList.toggle('expanded');
            descToggle.setAttribute('aria-expanded', String(expanded));
            descToggle.textContent = expanded ? t.lessDesc : t.moreDesc;
          }
          return;
        }
        const authorBtn = e.target.closest('[data-author-query]');
        if (authorBtn) {
          const q = authorBtn.dataset.authorQuery;
          if (q) {
            state.savedOnly = false;
            state.category = 'all';
            state.query = q;
            el.searchInput.value = q;
            applyFilterAndSort(true, 'push');
            showToast(STRINGS[state.lang].toastAuthorFilter(q));
            window.scrollTo({ top: 0, behavior: 'smooth' });
          }
          return;
        }
        const bmBtn = e.target.closest('[data-bookmark-no]');
        if (bmBtn) {
          toggleBookmark(Number(bmBtn.dataset.bookmarkNo));
          return;
        }
        const shareBtn = e.target.closest('[data-share-no]');
        if (shareBtn) {
          handleCopyBookLink(Number(shareBtn.dataset.shareNo), shareBtn, false);
          return;
        }
        const readBtn = e.target.closest('[data-preview-no]');
        if (readBtn) {
          const book = BOOK_BY_NO.get(Number(readBtn.dataset.previewNo));
          if (book) {
            const hasInlineMedia = (book.contentFormat === 'audio' || book.contentFormat === 'photo') && book.mediaUrl;
            const isSingleExternalSource =
              book.sourceType === 'external' && !hasInlineMedia && (!book.altSources || book.altSources.length === 0);
            if (isSingleExternalSource) {
              showToast(STRINGS[state.lang].toastOpeningExternal(book.sourceLabel));
              window.open(book.externalUrl, '_blank', 'noopener,noreferrer');
            } else {
              openPreview(book, true);
            }
          }
          return;
        }
        const catBtn = e.target.closest('[data-cat-filter]');
        if (catBtn) {
          state.savedOnly = false;
          state.category = catBtn.dataset.catFilter;
          applyFilterAndSort(true, 'push');
          window.scrollTo({ top: 0, behavior: 'smooth' });
        }
      }
      el.booksGrid.addEventListener('click', handleGridClick);
      el.spotlightGrid.addEventListener('click', handleGridClick);

      // Brand Home link: reset to full unfiltered catalog (preserving language & text size)
      el.brandHomeLink.addEventListener('click', (e) => {
        if (e.metaKey || e.ctrlKey || e.shiftKey || e.altKey || e.button !== 0) return;
        e.preventDefault();
        const hadChanges =
          state.savedOnly ||
          state.query.trim() !== '' ||
          state.category !== 'all' ||
          state.sort !== 'featured';
        state.query = '';
        state.category = 'all';
        state.savedOnly = false;
        state.sort = 'featured';
        el.searchInput.value = '';
        el.sortSelect.value = 'featured';
        applyFilterAndSort(true, hadChanges ? 'push' : 'replace');
        window.scrollTo({ top: 0, behavior: 'smooth' });
      });

      // Text size toggle
      el.textSizeGroup.addEventListener('click', (e) => {
        const btn = e.target.closest('.size-btn');
        if (!btn) return;
        const next = btn.dataset.scale;
        if (!next || next === state.textScale) return;
        applyTextScale(next);
        try { localStorage.setItem(STORAGE_SCALE_KEY, next); } catch (_) {}
      });

      // Language toggle
      [el.langEnBtn, el.langTeBtn].forEach((btn) => {
        btn.addEventListener('click', () => {
          const next = btn.dataset.lang;
          if (next === state.lang) return;
          state.lang = next;
          try { localStorage.setItem(STORAGE_LANG_KEY, next); } catch (_) {}
          populateControls();
          if (state.sort === 'title-asc' || state.sort === 'author-asc') {
            applyFilterAndSort(false, 'replace');
          } else {
            renderBooks();
            syncUrl('replace');
          }
        });
      });

      // Instant search (IME-safe; pushes one history step when starting a new search, replaces while typing)
      let searchTimer = null;
      let isComposing = false;
      let searchHasHistoryEntry = false;
      function handleSearchChange(immediate = false) {
        const nextVal = el.searchInput.value;
        const hadNonEmpty = searchHasHistoryEntry;
        const hasNonEmpty = nextVal.trim() !== '';
        state.query = nextVal;
        el.clearSearchBtn.classList.toggle('visible', nextVal !== '');
        const run = () => {
          let mode = 'replace';
          if (!hadNonEmpty && hasNonEmpty) {
            mode = 'push';
            searchHasHistoryEntry = true;
          } else if (!hasNonEmpty) {
            searchHasHistoryEntry = false;
          }
          applyFilterAndSort(true, mode);
        };
        clearTimeout(searchTimer);
        if (immediate) {
          run();
        } else {
          searchTimer = setTimeout(run, 60);
        }
      }
      el.searchInput.addEventListener('compositionstart', () => {
        isComposing = true;
      });
      el.searchInput.addEventListener('compositionend', () => {
        isComposing = false;
        handleSearchChange(true);
      });
      el.searchInput.addEventListener('input', () => {
        if (isComposing) return;
        handleSearchChange(false);
      });

      // Home selector: Spotlight + 11 collection shelves, one merged row.
      // Tiles are never rebuilt on click (only re-rendered on language
      // switch), so the browser keeps keyboard focus on whichever tile was
      // just activated -- no manual focus-restoration needed here.
      el.homeSelector.addEventListener('click', (e) => {
        const spotlightTile = e.target.closest('#homeSelectorSpotlight');
        if (spotlightTile) {
          state.savedOnly = false;
          state.category = 'all';
          applyFilterAndSort(true, 'push');
          return;
        }
        const tile = e.target.closest('.home-selector-tile[data-cat]');
        if (!tile) return;
        const targetCat = tile.dataset.cat;
        const alreadyActive = !state.savedOnly && state.category === targetCat;
        state.savedOnly = false;
        state.category = alreadyActive ? 'all' : targetCat;
        applyFilterAndSort(true, 'push');
      });

      // Saved toggle now lives in the header, not the shelf strip
      el.savedChip.addEventListener('click', () => {
        state.savedOnly = !state.savedOnly;
        if (state.savedOnly) state.category = 'all';
        applyFilterAndSort(true, 'push');
      });

      // Sub-category drilldown chips
      el.subChips.addEventListener('click', (e) => {
        const chip = e.target.closest('.chip[data-cat]');
        if (!chip) return;
        state.savedOnly = false;
        state.category = chip.dataset.cat;
        applyFilterAndSort(true, 'push');
      });

      el.clearSearchBtn.addEventListener('click', () => {
        const hadQuery = state.query.trim() !== '';
        state.query = '';
        searchHasHistoryEntry = false;
        el.searchInput.value = '';
        el.searchInput.focus();
        applyFilterAndSort(true, hadQuery ? 'push' : 'replace');
      });

      el.sortSelect.addEventListener('change', () => {
        state.sort = el.sortSelect.value;
        applyFilterAndSort(true, 'push');
      });

      // Format chips (Books & Essays / Music & Audio / Photo Gallery)
      el.formatChips.addEventListener('click', (e) => {
        const chip = e.target.closest('.chip');
        if (!chip) return;
        state.format = chip.dataset.format;
        applyFilterAndSort(true, 'push');
      });

      el.eraChips.addEventListener('click', (e) => {
        const chip = e.target.closest('.chip');
        if (!chip) return;
        state.era = chip.dataset.era;
        applyFilterAndSort(true, 'push');
      });

      // Reset filters
      el.resetFiltersBtn.addEventListener('click', () => {
        state.query = '';
        searchHasHistoryEntry = false;
        state.category = 'all';
        state.format = 'all';
        state.era = 'all';
        state.savedOnly = false;
        state.confirmedOpenOnly = false;
        el.searchInput.value = '';
        applyFilterAndSort(true, 'push');
      });

      el.confirmedOpenChip.addEventListener('click', () => {
        state.confirmedOpenOnly = !state.confirmedOpenOnly;
        applyFilterAndSort(true, 'push');
      });

      const STORAGE_THEME_KEY = 'telugu_catalog_theme';
      el.themeToggleBtn.addEventListener('click', () => {
        state.theme = state.theme === 'dark' ? 'light' : 'dark';
        document.documentElement.setAttribute('data-theme', state.theme);
        try { localStorage.setItem(STORAGE_THEME_KEY, state.theme); } catch (_) {}
        const t = STRINGS[state.lang];
        el.themeToggleBtn.setAttribute('aria-label', state.theme === 'dark' ? t.themeToggleToLight : t.themeToggleToDark);
        el.themeToggleBtn.title = state.theme === 'dark' ? t.themeToggleToLight : t.themeToggleToDark;
        el.themeToggleBtn.setAttribute('aria-pressed', String(state.theme === 'light'));
        const meta = document.querySelector('meta[name="theme-color"]');
        if (meta) meta.setAttribute('content', state.theme === 'dark' ? '#B84A39' : '#1B3B33');
      });

      function setFiltersPanelOpen(open) {
        el.filtersPanel.hidden = !open;
        el.filtersToggleBtn.setAttribute('aria-expanded', String(open));
      }

      el.filtersToggleBtn.addEventListener('click', () => {
        setFiltersPanelOpen(el.filtersPanel.hidden);
      });

      document.addEventListener('click', (e) => {
        if (el.filtersPanel.hidden) return;
        if (el.filtersPanel.contains(e.target) || el.filtersToggleBtn.contains(e.target)) return;
        setFiltersPanelOpen(false);
      });

      document.addEventListener('keydown', (e) => {
        if (e.key !== 'Escape' || el.filtersPanel.hidden) return;
        setFiltersPanelOpen(false);
        el.filtersToggleBtn.focus();
      });

      // Back to top button
      window.addEventListener('scroll', () => {
        el.backToTopBtn.classList.toggle('visible', window.scrollY > 500);
      }, { passive: true });

      el.backToTopBtn.addEventListener('click', () => {
        window.scrollTo({ top: 0, behavior: 'smooth' });
      });

      // Load more
      el.loadMoreBtn.addEventListener('click', () => {
        const prevShown = state.visibleCount;
        state.visibleCount = Math.min(state.visibleCount + PAGE_SIZE, state.filtered.length);
        const t = STRINGS[state.lang];
        const frag = document.createDocumentFragment();
        for (let i = prevShown; i < state.visibleCount; i++) {
          frag.appendChild(createBookCard(state.filtered[i], i));
        }
        el.booksGrid.appendChild(frag);
        el.resultsCount.innerHTML = t.showingCount(state.visibleCount, state.filtered.length, BOOKS.length);
        const remaining = state.filtered.length - state.visibleCount;
        if (remaining > 0) {
          el.loadMoreBtn.textContent = t.loadMore(remaining);
        } else {
          el.loadMoreWrap.hidden = true;
        }
      });

      function restoreFromUrl(isInitial = false) {
        isRestoringHistory = true;
        try {
          const params = new URLSearchParams(window.location.search);
          const langParam = params.get('lang');
          if (langParam === 'te' || langParam === 'en') {
            state.lang = langParam;
          }
          state.savedOnly = params.get('saved') === '1';
          state.confirmedOpenOnly = params.get('open') === '1';
          const catParam = params.get('cat');
          state.category = catParam ? resolveCategoryParam(catParam) : 'all';
          const qParam = params.get('q') || '';
          state.query = qParam;
          searchHasHistoryEntry = qParam.trim() !== '';
          el.searchInput.value = qParam;
          const sortParam = params.get('sort');
          state.sort =
            sortParam && Object.prototype.hasOwnProperty.call(STRINGS.en.sortOptions, sortParam)
              ? sortParam
              : 'featured';

          populateControls();
          applyFilterAndSort(true, 'none');

          const bookParam = params.get('book');
          if (bookParam && /^\d+$/.test(bookParam)) {
            const targetBook = BOOK_BY_NO.get(Number(bookParam));
            if (targetBook && (!el.previewDialog.open || !state.activeBook || state.activeBook.no !== targetBook.no)) {
              openPreview(targetBook, false);
            }
          } else if (el.previewDialog.open) {
            closingFromHistory = true;
            modalPushedHistory = false;
            el.previewDialog.close();
          }
        } finally {
          isRestoringHistory = false;
        }
        if (isInitial) {
          syncUrl('replace');
        }
      }

      window.addEventListener('popstate', () => {
        restoreFromUrl(false);
      });

      // Initialize from URL
      restoreFromUrl(true);
    })();
  </script>
</body>
</html>
"""


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--external",
        type=Path,
        default=None,
        help=(
            "Optional path to a supplementary JSON file (e.g. external_books.json) "
            "with non-Drive-hosted books to merge in. Never affects the default "
            "build when omitted."
        ),
    )
    parser.add_argument(
        "--featured",
        type=Path,
        default=None,
        help=(
            "Optional path to a featured.json overlay (hand-curated spotlight entries "
            "pointing at existing catalog_no values). Never affects the default build "
            "when omitted."
        ),
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=HTML_OUT,
        help=f"Output HTML path (default: {HTML_OUT.name}, i.e. the live file).",
    )
    args = parser.parse_args()

    if not JSON_IN.exists():
        raise FileNotFoundError(f"Catalog JSON not found at {JSON_IN}. Run parse_catalog.py first.")

    with JSON_IN.open("r", encoding="utf-8") as f:
        all_books = json.load(f)

    books = [b for b in all_books if b["catalog_no"] not in DEAD_DRIVE_NOS]
    skipped_dead = len(all_books) - len(books)

    descriptions: dict[str, dict] = {}
    if DESC_IN.exists():
        with DESC_IN.open("r", encoding="utf-8") as f:
            descriptions = json.load(f)

    covers: dict[str, str] = {}
    if COVERS_IN.exists():
        with COVERS_IN.open("r", encoding="utf-8") as f:
            covers = json.load(f)

    external_count = 0
    if args.external is not None:
        if not args.external.exists():
            raise FileNotFoundError(f"--external path not found: {args.external}")
        with args.external.open("r", encoding="utf-8") as f:
            external_data = json.load(f)
        books = books + external_data.get("books", [])
        descriptions.update(external_data.get("descriptions", {}))
        external_count = len(external_data.get("books", []))

    featured_data: dict = {"entries": [], "calendar_themes": []}
    if args.featured is not None:
        if not args.featured.exists():
            raise FileNotFoundError(f"--featured path not found: {args.featured}")
        with args.featured.open("r", encoding="utf-8") as f:
            featured_data = json.load(f)

    payload = build_compact_payload(books, descriptions, covers)
    inline_json = safe_inline_json(payload)
    html = HTML_TEMPLATE.replace("__CATALOG_JSON__", inline_json)
    html = html.replace(
        "__FEATURED_JSON__",
        safe_inline_json({
            "entries": featured_data.get("entries", []),
            "calendar_themes": featured_data.get("calendar_themes", []),
            "editors_picks": featured_data.get("editors_picks", {}).get("entries", []),
        }),
    )

    with args.out.open("w", encoding="utf-8") as f:
        f.write(html)

    extra = f", +{external_count} external" if external_count else ""
    print(
        f"Built {args.out.name}: {args.out.stat().st_size:,} bytes "
        f"({len(books):,} books{extra}, {skipped_dead} dead links excluded, {len(payload['categories'])} categories, "
        f"{len(descriptions)} descriptions, {len(covers)} real covers)"
    )


if __name__ == "__main__":
    main()
