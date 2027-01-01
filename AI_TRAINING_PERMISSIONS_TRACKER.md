# AI Training Data — Content & Permissions Tracker

Tracks what content this project has gathered, by source, and its current legal/permission status for use as AI training data. This is a planning document, separate from the per-row `rights_status`/`provenance` fields already recorded on every catalog entry (see `DATA_LICENSE.md` and `huggingface_dataset/README.md` for those). Here the unit is the **source**, not the individual book — useful for deciding where to spend legal-clearance effort next.

Last updated: 2026-12-31.

## Status legend

- **Clear** — usable for AI training today, no further permission needed.
- **Mixed** — some items individually cleared, most not; per-item `rights_status` already distinguishes them.
- **Unknown (default)** — no individual verification done; rights unclear, treat as not cleared.
- **Outreach pending** — a specific person/organization has been identified to ask, contact not yet resolved.
- **Likely restricted** — flagged reasons to expect "no" or a hard "ask first," not yet attempted.
- **Restricted** — the source has explicitly and confirmedly prohibited reuse beyond personal/research access; added to the catalog for discoverability/linking only, never for AI training.

## Sources

| Source | Items | Status | Notes |
|---|---|---|---|
| **Catalog's own curated metadata** (human-directed, AI-assisted titles, years, and bilingual descriptions compiled by this project) | ~21,134 rows across 15 sources | **Clear** | Released under CC BY 4.0 by Sunil Vemuri & Prof. Rao Vemuri, with per-row AI origin, grounding, and human-review status transparently recorded in `provenance`. Covers only the catalog metadata layer — not the underlying books. Ready to publish/use today (`huggingface_dataset/README.md` already packages this). |
| **Free Gurukul Education Foundation catalog** (`book_descriptions.json`) | 3,438 | **Unknown (default)** | Free Gurukul compiled and shares these PDFs (NGO Regd. No: 315/2018), but neither they nor we have verified copyright status per book. All marked `link-only-unknown`. No contact made yet. |
| **eemaata.com** (Telugu literary webzine) | 4,432 | **Unknown (default)** | Original webzine content, author-retained copyright presumed, no blanket license identified. All but 6 marked `link-only-unknown`. No contact made yet — would need eemaata's editors/contributing authors, likely many individual authors rather than one rightsholder. |
| **Internet Archive / Digital Library of India (DLI)** | 2,477 | **Clear (mostly)** | 2,438 `confirmed-open`, 19 `restricted` (explicit DLI in-copyright flag), 19 `link-only-presumed-in-copyright` (modern author, death+60 years not yet elapsed), 1 `link-only-in-copyright` (Chalam play, DLI-confirmed). Resolved on 2026-12-31: queried archive.org's own metadata API for every remaining `link-only-unknown` item (2,408) to get each one's actual publication date, then reclassified any dated 1965 or earlier to `confirmed-open` (the same conservative threshold the Wikisource harvest uses) — every single one came back dated 1821-1923, comfortably inside the pre-1924 public-domain cutoff, so all 2,408 qualified with no exceptions. Each reclassified row carries a `rights_note` recording the verified year. This is now the best-cleared source in the catalog after the project's own metadata and Project Gutenberg. |
| **maganti.org** (Maganti Vamsi Mohan's Telugu culture archive) | 958 | **Outreach pending** | No site-wide license; page-level notice-and-takedown only. All `link-only-unknown` except 4 `restricted`. Outreach already sent to Prof. Rao Vemuri (2026-12-26) asking him to introduce Sunil to Vamsi Mohan for a broader permissions conversation — the site's AIR oral-history audio archive (~1,000+ recordings, not yet in this count) was separately assessed as the single most valuable Telugu-AI asset on the site, and the hardest to clear (commercial 78 RPM/film recordings likely still rights-encumbered). |
| **koumudi.net** | 258 | **Unknown (default)** | All `link-only-unknown`. No contact made yet. |
| **Vanguri Foundation** | 120 | **Unknown (default)** | 118 `link-only-unknown`, 2 `restricted`. No contact made yet; a foundation is often an easier single point of contact than an individual webzine's many authors. |
| **Telugu Wikisource** | 402 | **Mixed, mostly Clear** | Wikimedia projects are inherently open-licensed (CC BY-SA or public domain by Wikisource policy); 279 `confirmed-open`, 8 `restricted`, 115 `link-only-unknown`. Grew from 45 to 402 on 2026-12-30 via a new harvest (357 items) that conservatively defaults to `link-only-unknown` for anything lacking an explicit PD/CC category or year-based inference, or carrying a copyright notice despite an open-looking category — methodology reviewed and looks sound, no reclassification needed. |
| **StoryWeaver (Pratham Books)** | 983 | **Clear** | CC BY 4.0 Telugu children's picture books, added 2026-12-30. All 983 `confirmed-open` — the license is stated site-wide by Pratham Books, no per-item ambiguity. 686 have descriptions copied verbatim from StoryWeaver's own metadata (`provenance.origin: source_human_metadata`); 297 have an AI-written description grounded in that same metadata (no full story text read in either case). |
| **Project Gutenberg** | 6 | **Clear** | All 6 (Mahidhara Ramamohan Rao novels) checked directly against Gutenberg's own rights line, which reads "Public domain in the USA" for each — reclassified from an earlier, incorrect blanket `restricted` tag to `confirmed-open` on 2026-12-30. |
| **Prof. Rao Vemuri's own works** (`rao_vemuri_works.json`, not yet merged into the live catalog) | 19 books + 30 short stories | **Outreach pending / self-clearable** | The cleanest possible acquisition in the whole project — he's a co-curator and directly reachable, so his self-published full-length books need only his own sign-off (no third-party rights tracing). One book (a Ramanujan essay collection) is already CC BY-SA 4.0. The 30 short stories are murkier — originally published in third-party magazines/anthologies (Andhra Patrika, eemaata, TANA/ATA souvenirs), so would need individual checking even after his sign-off on the collection as a whole. |
| **Saaranga** (contemporary Telugu literary webzine) | 6,584 | **Unknown (default)** | Major modern discovery (fiction, poetry, translations, interviews, essays), added in the Wave 2 merge (2026-12-31). All `link-only-unknown`, author-retained copyright presumed. No contact made yet — a single editorial team, likely an easier point of contact than eemaata's many individual authors. |
| **Endangered Archives Programme (EAP038)**, British Library | 11 | **Restricted** | 11 volume-level entries (2 *Navasakthi* 1937-39, 9 *Prajasakthi* 1942-47 — historical Telugu Communist-movement newspapers), added 2026-12-31. All `restricted`: the source's own EAP038/6 collection page explicitly states "Access is for research purposes only." Fine for discovery/linking (we host nothing), not usable for AI training. A real public-domain argument exists independently (anonymous/periodical works get 60 years from publication under Indian copyright law, long since elapsed for 1937-47 issues) but doesn't override EAP's own access restriction on its digitized copies. |
| **Bloom Library** | 1 | **Clear** | A single net-new CC0 4.0 Telugu children's picture book ("The Helpful Hen," 2025), added 2026-12-31 alongside the EAP038 merge. CC0 is a public-domain dedication — no permission needed, no ambiguity. |
| **Internet Archive (Pre-1924)** | 800 | **Unknown (default)** | Pre-1924 Telugu classics, grammars, and dictionaries harvested directly from Internet Archive's broader catalog (distinct from the DLI collection). All `link-only-unknown`. Top candidate, alongside Bharati below, for the Wikidata author-death+60 public-domain screener (see Suggested next steps). |
| **Internet Archive (Bharati)** | 142 | **Unknown (default)** | Archival issues (1924-1965) of *Bharati*, the landmark Telugu literary monthly, added in the Wave 2 merge. All `link-only-unknown`. Strong India death+60 public-domain candidate given the 1924-1965 publication window. |
| **Vihanga** | 421 | **Unknown (default)** | Peer-reviewed Telugu women's literature magazine (ISSN 2278-4780), added in the Wave 2 merge. All `link-only-unknown`, author-retained copyright presumed. No contact made yet. |
| **Library of Congress** | 93 | **Unknown (default)** | Mostly pre-1924 digitized Telugu grammars, dictionaries, and historical pamphlets, added in the Wave 2 merge. 1 `confirmed-open`, 92 `link-only-unknown` pending individual verification — another good public-domain screening candidate given the era. |

## What "Clear" actually requires, as a checklist

For any source to move from "Unknown" to genuinely AI-training-ready, each of these needs a yes:

1. Is the original work itself out of copyright (public domain), or
2. Does the current rightsholder (author, publisher, estate, or an organization with authority to grant it) give explicit permission for AI training use, and
3. Do we have that permission in a form we can point to later (an email, a published license, a signed agreement) — not just a verbal understanding.

Most of the "Unknown (default)" rows above fail step 3 today even where step 1 or 2 might actually hold — nobody has asked yet.

## Suggested next steps, roughly in order of effort-to-value

1. **Publish the metadata-only Hugging Face dataset now** — it's already clear, costs nothing further, and is useful on its own (bilingual title/author/description data for Telugu NLP).
2. **Close the loop with Prof. Rao Vemuri on his own works** — lowest-effort, highest-certainty full-text acquisition available. Needs one more email/conversation, not a legal process.
3. ~~**DLI/archive.org**: push further case-by-case public-domain classification~~ — **done 2026-12-31**, see the DLI row above.
4. **Reach out to Vanguri Foundation and koumudi.net** — likely single points of contact (a foundation, a magazine), simpler than per-author outreach.
5. **maganti.org** — resume outreach once Rao Vemuri responds about introducing Vamsi Mohan; treat the AIR audio archive as a separate, harder, longer-term negotiation.
6. **eemaata.com and Saaranga** — hardest: many individual contributing authors rather than one rightsholder, though each has a single editorial team worth asking about a blanket approach before going author-by-author.
7. **Wikidata author-death+60 public-domain screening** — a deterministic (zero-LLM) SPARQL screener (`wikidata_pd_screener.py`) across the ~3,419 historical IA/DLI/Bharati/Pre-1924 books, flagging candidates whose authors died before 1966 (India copyright term expired) for individual review. Does not auto-reclassify `rights_status` — output is a reviewable list only.

## Maintenance note

This file should be regenerated/updated whenever a source's permission status changes materially (an outreach reply comes in, a new source is added, a block of items gets individually recleared). The authoritative per-item data always lives in `rights_status` + `provenance` on each catalog entry; this file is a rollup for planning, not a second source of truth — if the two ever disagree, trust the per-item data and fix this file.
