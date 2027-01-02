# Source Decisions — Inclusion & AI-Training Status Tracker

Tracks every source this project has evaluated — whether it's in the catalog today, still
being evaluated, or rejected/parked — and, for sources that are in, their legal/permission
status for use as AI training data. This is a planning document, separate from the per-row
`rights_status`/`provenance` fields already recorded on every catalog entry (see
`DATA_LICENSE.md` and `huggingface_dataset/README.md` for those). Here the unit is the
**source**, not the individual book.

A source gets two independent verdicts, because they answer different questions:
- **Site inclusion** asks "can we legitimately link out to this?" — a low bar (genuine
  Telugu-language content, a linkable host, no dedup conflict with what's already in).
  `rights_status` does not gate this: we host nothing, we only link.
- **AI-training status** asks "can the underlying work feed a training dataset?" — a much
  higher bar requiring individual, evidenced rights clearance.

Last updated: 2027-01-01.

## Site-inclusion status legend

- **Included** — linked in the live catalog today.
- **Evaluating** — actively being investigated, no verdict yet.
- **Outreach pending** — a specific contact has been identified and asked; awaiting reply
  before inclusion can proceed (usually because bulk/automated access needs permission).
- **Parked** — evaluated, technically includable, but low enough value (tiny item count,
  access friction) that it's not worth pursuing right now. Revisit if circumstances change.
- **Rejected** — evaluated and excluded, with a concrete reason (wrong content, dead/hostile
  domain, explicit terms prohibiting linking, etc.).

## AI-training status legend

- **Clear** — usable for AI training today, no further permission needed.
- **Mixed** — some items individually cleared, most not; per-item `rights_status` already
  distinguishes them.
- **Unknown (default)** — no individual verification done; rights unclear, treat as not
  cleared.
- **Outreach pending** — a specific person/organization has been identified to ask, contact
  not yet resolved.
- **Likely restricted** — flagged reasons to expect "no" or a hard "ask first," not yet
  attempted.
- **Restricted** — the source has explicitly and confirmedly prohibited reuse beyond
  personal/research access; added to the catalog for discoverability/linking only, never for
  AI training.
- **N/A** — not applicable (source not included in the catalog, so no underlying works to
  clear).

## Included sources

| Source | Items | Site Inclusion | AI-Training Status | Notes |
|---|---|---|---|---|
| **Catalog's own curated metadata** (human-directed, AI-assisted titles, years, and bilingual descriptions compiled by this project) | ~22,094 rows across 21 sources | Included | **Clear** | Released under CC BY 4.0 by Sunil Vemuri & Prof. Rao Vemuri, with per-row AI origin, grounding, and human-review status transparently recorded in `provenance`. Covers only the catalog metadata layer — not the underlying books. Ready to publish/use today (`huggingface_dataset/README.md` already packages this). |
| **Free Gurukul Education Foundation catalog** (`book_descriptions.json`) | 3,438 | Included | **Unknown (default)** | Free Gurukul compiled and shares these PDFs (NGO Regd. No: 315/2018), but neither they nor we have verified copyright status per book. All marked `link-only-unknown`. No contact made yet. |
| **eemaata.com** (Telugu literary webzine) | 4,432 | Included | **Unknown (default)** | Original webzine content, author-retained copyright presumed, no blanket license identified. All but 6 marked `link-only-unknown`. No contact made yet — would need eemaata's editors/contributing authors, likely many individual authors rather than one rightsholder. |
| **Internet Archive / Digital Library of India (DLI)** | 2,477 | Included | **Clear (mostly)** | 2,438 `confirmed-open`, 19 `restricted` (explicit DLI in-copyright flag), 19 `link-only-presumed-in-copyright` (modern author, death+60 years not yet elapsed), 1 `link-only-in-copyright` (Chalam play, DLI-confirmed). Resolved on 2026-12-31: queried archive.org's own metadata API for every remaining `link-only-unknown` item (2,408) to get each one's actual publication date, then reclassified any dated 1965 or earlier to `confirmed-open` — all 2,408 came back dated 1821-1923, comfortably inside the pre-1924 cutoff, so all qualified. Each reclassified row carries a `rights_note` recording the verified year. |
| **maganti.org** (Maganti Vamsi Mohan's Telugu culture archive) | 958 | Included | **Outreach pending** | No site-wide license; page-level notice-and-takedown only. All `link-only-unknown` except 4 `restricted`. Outreach already sent to Prof. Rao Vemuri (2026-12-26) asking him to introduce Sunil to Vamsi Mohan for a broader permissions conversation — the site's AIR oral-history audio archive (~1,000+ recordings, not yet in this count) was separately assessed as the single most valuable Telugu-AI asset on the site, and the hardest to clear (commercial 78 RPM/film recordings likely still rights-encumbered). |
| **koumudi.net** | 258 | Included | **Unknown (default)** | All `link-only-unknown`. No contact made yet. |
| **Vanguri Foundation** | 120 | Included | **Unknown (default)** | 118 `link-only-unknown`, 2 `restricted`. No contact made yet; a foundation is often an easier single point of contact than an individual webzine's many authors. |
| **Telugu Wikisource** | 402 | Included | **Mixed, mostly Clear** | Wikimedia projects are inherently open-licensed (CC BY-SA or public domain by Wikisource policy); 279 `confirmed-open`, 8 `restricted`, 115 `link-only-unknown`. |
| **StoryWeaver (Pratham Books)** | 983 | Included | **Clear** | CC BY 4.0 Telugu children's picture books. All 983 `confirmed-open` — the license is stated site-wide, no per-item ambiguity. |
| **Project Gutenberg** | 6 | Included | **Clear** | All 6 (Mahidhara Ramamohan Rao novels) checked directly against Gutenberg's own rights line: "Public domain in the USA." Re-surveyed 2027-01-01 against Gutenberg's full Telugu browse list — confirmed this is their complete Telugu catalog, nothing missing. |
| **Prof. Rao Vemuri's own works** (`rao_vemuri_works.json`, not yet merged into the live catalog) | 19 books + 30 short stories | Evaluating | **Outreach pending / self-clearable** | The cleanest possible acquisition in the whole project — he's a co-curator and directly reachable, so his self-published full-length books need only his own sign-off. One book is already CC BY-SA 4.0. The 30 short stories are murkier (originally published in third-party magazines/anthologies) — would need individual checking even after his sign-off on the collection as a whole. Staged on the unmerged `rao-drafts-pending` branch. |
| **Saaranga** (contemporary Telugu literary webzine) | 6,584 | Included | **Unknown (default)** | Fiction, poetry, translations, interviews, essays. All `link-only-unknown`, author-retained copyright presumed. No contact made yet — a single editorial team, likely an easier point of contact than eemaata's many individual authors. |
| **Endangered Archives Programme (EAP038)**, British Library | 11 | Included | **Restricted** | 11 volume-level entries (historical Telugu Communist-movement newspapers). The source's own collection page explicitly states "Access is for research purposes only." Fine for discovery/linking (we host nothing), not usable for AI training. |
| **Bloom Library** | 1 | Included | **Clear** | A single net-new CC0 4.0 Telugu children's picture book ("The Helpful Hen," 2025). CC0 is a public-domain dedication — no permission needed, no ambiguity. Cross-linked with its StoryWeaver mirror ("I Can Help!") via the `sources` field, 2026-12-31. |
| **Internet Archive (Pre-1924)** | 799 | Included | **Unknown (default)** | Pre-1924 Telugu classics, grammars, and dictionaries, distinct from the DLI collection. All `link-only-unknown` except 49 reclassified `confirmed-open` 2027-01-01 via `wikidata_pd_screener.py` (author death before 1966). One item (a French novel mistagged as Telugu by archive.org's own metadata) removed from the catalog entirely 2027-01-01 — see the Internet Archive deep-dive note below. |
| **Internet Archive (Bharati)** | 142 | Included | **Mixed** | Archival issues (1924-1965) of *Bharati*, the landmark Telugu literary monthly. Most `link-only-unknown`; some reclassified `confirmed-open` 2027-01-01 via the same Wikidata screener pass (editor Gannavarapu Subbaramayya, d.1963, across 9 issues). |
| **Vihanga** | 421 | Included | **Unknown (default)** | Peer-reviewed Telugu women's literature magazine (ISSN 2278-4780). All `link-only-unknown`, author-retained copyright presumed. No contact made yet. |
| **Library of Congress** | 93 | Included | **Unknown (default)** | Mostly pre-1924 digitized Telugu grammars, dictionaries, and historical pamphlets. 1 `confirmed-open`, 92 `link-only-unknown` pending individual verification. |
| **andhrabharati.com** | 153 | Included | **Likely restricted** | Harvested 2027-01-01 from the site's own `SiteMap.html` (275 raw sitemap nodes → 153 catalog-worthy entries after collapsing each of the three classical epics — Molla's Ramayanam, the Kavitrayam Bharatam, Pothana's Bhagavatam — into one entry apiece instead of one per kanda/parva/skandham, dropping generic section-index pages, and deduplicating works cross-listed under two sections). Covers shatakalu (46), modern poetry (25), folk songs/harikatha (23), classical kavyas (19), devotional kirtana collections (15), plays (6), and smaller language/history/dharma/children sections. All `link-only-unknown` — the dictionary section's "All rights reserved" notice doesn't extend site-wide, but no blanket open license was found either. 23 of the 153 titles are the same classical work already catalogued via Wikisource/IA/Free Gurukul as independently-transcribed HTML rather than scanned copies; kept as separate rows under the existing edition-preservation precedent, not cross-linked. No contact made yet. |
| **telugubhagavatam.org** + sister site **teluguramayanah.com** | 17 | Included | **Unknown (default)** | Harvested 2027-01-01. Site run by Voolapalli Sambasiva Rao (Singapore) since 2013, dedicated to an annotated, word-by-word edition of Pothana's Telugu Bhagavatam plus related texts. Mapped all 22 `?library` branches (2 transiently returned a PHP/MySQL error on first fetch, resolved on retry) plus the `?Pustakamulu` page; most turned out to be either (a) navigation/format-directory pages (app/Kindle/YouTube links, a glossary of excerpts) with no standalone text of their own, or (b) multi-author/multi-work miscellanies (the 96-link `kathalu` story collection, the 14-link `Rachanalu` essay collection, the 9-link stotra/kirtana collection, a 5-link simplified-recitation aid) too heterogeneous to responsibly fold into one catalog row — all of these were left out rather than guessed at. The 14 branches that are each a single coherent composition were kept, one row apiece: Narayaniyamu, Bhagavata Saurabhamu, Bhagavata Vaijayanthika, the Prahlada Bhakti yakshaganam, the three-kanda Dvipada Bhagavatamu (collapsed to one row), Krishna Shatakam, Avatara Mimamsa, Srikrishna Karnamritam, Yadu Vamsamu, Telugu Bhagavata Mahatmyam, Bammera Pothana's biography, Gajendra Moksha Rahasyartham, Bala Dvipada Bhagavatam, and Vishnu Sahasranama with Shankara's commentary — plus one multi-work sub-item pulled out of the `books` branch, Veerabhadra Vijayamu, and the site's own core annotated Srimad Bhagavatam edition itself. 3 of the 17 titles (Krishna Shatakam, Srikrishna Karnamritam, and the main Bhagavatam) duplicate works already catalogued from andhrabharati.com, Internet Archive (DLI), or Free Gurukul's own collection; kept as separate rows per the established edition-preservation precedent rather than cross-linked, since this site's own annotated/word-meaning treatment is a genuinely distinct presentation. Also added **teluguramayanah.com**, the project's declared "2nd library site": only Balakanda is published so far (explicitly dated 17.04.2024, with the other five kandas not yet live), spot-checked and confirmed to hold real, complete verse-by-verse Sanskrit text with word glosses and prose meaning — added as one row, clearly noted as Balakanda-only. All `link-only-unknown`. No contact made yet. |
| **kathanilayam.com** (కథానిలయం, Katha Nilayam) | 1 gateway entry (real scale: ~90,000-110,000+ individual short-story PDFs) | Included (gateway only) | **Unknown** | Added 2027-01-01 as a single "browse externally" catalog row rather than catalogued story-by-story — see candidate-evaluation note below for the full scale rationale. A serious, legitimate institutional source (Srikakulam short-story research archive founded 1996 by Kalipatnam Rama Rao, now run by మనసు ఫౌండేషన్); whether to explode it into individual story entries (full-scale or a curated subset) remains an open decision. |
| **sanchika.com** (సంచిక, Sanchika — Telugu Sahitya Vedika) | 1 gateway entry (real scale: ~20,381 posts per its own sitemap) | Included (gateway only) | **Unknown** | Added 2027-01-01 as a single "browse externally" catalog row rather than catalogued post-by-post — an active Telugu literary webzine (stories, essays, poetry, reviews) since at least 2018. Whether to harvest it fully or as a curated subset remains an open decision, same as kathanilayam.com. |
| **ebooks.tirumala.org** (Tirumala Tirupati Devasthanams ePublications) | 797 (the full Telugu-language shelf; 9 exact-title duplicates from the site's own listing deduped to one row apiece) | Included | **Unknown (default)** | Harvested 2027-01-01. Mapped the site's `search.php?key=language&value=telugu&page=N` pagination (806 raw records across 41 pages; access is genuinely intermittent — full/partial outages and "Too many connections" errors came and went over the course of the harvest, requiring patient retries, not a one-shot fetch) and confirmed no robots.txt or site-wide anti-linking terms beyond a standard copyright footer. Covers classical epics (Mahabharata/Bhagavatam/Ramayana volumes, Puranas), devotional songs and keerthanas (Annamacharya/Tyagaraja), stotras and panchangam almanacs, saint biographies, and Vedic/grammar treatises — almost entirely devotional/classical content distinct in presentation from existing catalog entries even where the underlying classical work overlaps (andhrabharati.com, Internet Archive, telugubhagavatam.org), kept as separate rows per the established edition-preservation precedent. The site provides only romanized titles, not Telugu script, so `telugu_title` was generated via transliteration rather than scraped directly — a first for this catalog's source list. All `link-only-unknown`. The site's separate Sapthagiri Archive (576 items) and Bala Sapthagiri Archive (60 items) — TTD's own monthly devotional magazine, general and children's editions — were deliberately left out of this harvest given the site's extended unreliability during this session (the magazine-archive pagination endpoint saw stretches of full non-response, beyond ordinary retry budget); revisit as a separate follow-up. No contact made yet. |

## Candidates evaluated, not (yet) included

| Source | Items (est.) | Site Inclusion | AI-Training Status | Notes |
|---|---|---|---|---|
| **Literacy Cloud** (Room to Read) | 211 Telugu stories | **Outreach pending** | **Likely restricted** | Genuinely distinct content from StoryWeaver (197/211 are Room to Read's own, not reposted Pratham titles). Terms default all content to all-rights-reserved unless a specific work states otherwise, explicitly prohibit automated/bulk access without written consent, and carve out a "No Dataset Aggregation" clause that reserves AI-training rights even for individually CC-licensed works accessed via the platform. Outreach drafted 2027-01-01 (not yet sent) asking permission for (1) metadata linking and (2) clarifying the CC/dataset question. Sunil is checking with Prof. Rao Vemuri first to see if he knows a contact at Room to Read before deciding who sends it. |
| **CIIL Sanchika** (Central Institute of Indian Languages, Classical Telugu collection) | 5 (confirmed via OpenSearch feed) | **Parked** | **N/A** | DSpace institutional repository, fair-use/educational-access framing (not an open license). Its End User Agreement explicitly bans "unauthorized framing of or linking to the Site" without written permission. Too few items to justify the outreach effort right now — revisit if the collection grows. |
| **thulika.net** | 0 | **Rejected** | **N/A** | Previously described online as a one-person non-commercial Telugu short-story/essay site. As of 2027-01-01 the domain has been taken over and now serves Indonesian online-gambling spam content — no Telugu literature remains. |
| **GitHub "Free Telugu Digital Library"** | — | **Rejected** | **N/A** | Academic B.E./B.Tech study materials, not literature. Wrong content type for this catalog. |
| **E-Library Telangana** (private app, ~2 lakh free ebooks claimed) | unknown | **Rejected** | **N/A** | A personal app built by a Nalgonda college librarian (A. Durga Prasad), not a website — no stable per-item web URLs to link to, which our catalog needs. Telugu-language share of its claimed 2-lakh-ebook/9,000-journal catalog was never confirmed in news coverage either. Wrong format for this catalog regardless of content quality. |
| **SOAS Digital Collections** (Telugu Language Resources) | unknown | **Parked** | **N/A** | Assessed 2027-01-01. Automated fetches were blocked (403 WAF page for every URL tried). Web search confirms a dedicated Telugu section exists, but it's colonial-era/scholarly reference material — a 19th-century Telugu music treatise, William Carey's 1814 Telugu grammar, an English translation of Telugu folk tales — not living Telugu-script literature. Low value even if access were solved; not pursuing further unless circumstances change. |
| **Telangana State Central Library digitization** | ~10,000 Telugu books (reported) | **Parked** | **N/A** | Still mid-digitization as of the most recent news coverage found; reporting suggests eventual access would be "at a nominal cost," not free. Revisit once/if it actually goes live and its access terms are confirmed. |
| **pustakam.net** (పుస్తకం.నెట్) | ~2,500 posts | **Rejected** | **N/A** | Assessed 2027-01-01. Alive and active (posts dated into 2027), but it's a book-review/commentary/discussion blog — essays, reviews, author tributes, launch announcements. No full original texts found. Wrong content type: secondary commentary, not a source of readable original works. |
| **Telugu Wikibooks** (te.wikibooks.org) | 287 articles | **Parked** | **N/A** | Assessed 2027-01-01. Alive, but content is instructional/reference (dictionaries, an IT/Ubuntu guide, an inactive cookbook, Wikimedia-tools docs) — manuals, not fiction/poetry/narrative reading content. Wrong content type for this catalog, same reasoning as the rejected GitHub "Free Telugu Digital Library." |
| **ebooks.tirumala.org — non-Telugu languages & magazine archives** (English/Tamil/Hindi/Sanskrit/Kannada/Banjara ePublications, plus the separate Sapthagiri Archive (576) and Bala Sapthagiri Archive (60) monthly magazine back-issues) | ~537 non-Telugu ePublications + 636 magazine issues | **Evaluating** | **Unknown** | The Telugu-language ePublications shelf (797 items) was harvested and moved to the Included table above 2027-01-01. This row tracks what's left: the site's other six language shelves (out of scope for a Telugu catalog) and the Sapthagiri/Bala Sapthagiri monthly magazine archives, which were deliberately deferred this round given how unreliable the site's `series`-keyed search endpoint was during this session (stretches of total non-response, not just the ordinary "Too many connections" retry case). Revisit the magazine archives as a follow-up harvest. |
| **Let's Read Asia** (letsreadasia.org) | unknown | **Parked** | **N/A** | Assessed 2027-01-01. Asia Foundation children's-book platform; StoryWeaver's own blog documents a two-way content-sharing relationship with StoryWeaver (already 983 items in our catalog). SPA with no scriptable book list, so Telugu presence/scale unconfirmed — but any Telugu content here is highly likely the same StoryWeaver-sourced stories re-hosted, not novel. Would need a manual title-by-title overlap check before inclusion. |
| **Global Digital Library** (digitallibrary.io) | unknown | **Parked** | **N/A** | Assessed 2027-01-01. Norad/UNESCO/Global Book Alliance-funded children's-book platform, CC-licensed. Telugu presence itself unconfirmed (SPA, no server-rendered data). Known in the sector for aggregating the same CC stories as African Storybook/Room to Read/Book Dash/StoryWeaver — StoryWeaver lists it as a partner library. Likely duplicate even if Telugu content exists there. |
| **National Digital Library of India** (ndl.iitkgp.ac.in) | claims 5.5 lakh+ items (not Telugu-specific) | **Rejected** | **N/A** | Assessed 2027-01-01. A metadata discovery layer, not a genuine host — content lives elsewhere. Skews heavily academic/exam-prep (engineering, medical, GATE/UPSC/NET, theses), no dedicated literary-books facet. What Telugu literary material surfaces mostly points back into Digital Library of India scans already reachable via our existing Internet Archive (DLI) source — a redundant access path, not new content. |
| **SCERT Telangana** (scert.telangana.gov.in/e-Textbooks.htm) | ~10 Telugu-reader volumes (classes 1-10) | **Outreach pending** | **Unknown** | Assessed 2027-01-01. Domain was unreachable via scripted fetch (timeouts) from this environment, but third-party sites corroborate an official e-Textbooks page with free PDFs per grade, including a dedicated "Telugu First Language" reader per class (distinct from math/science texts in Telugu medium) — genuinely literary/educational reading material, not the dry technical coursework we rejected elsewhere (GitHub "Free Telugu Digital Library"). Needs a manual site visit to confirm exact titles/years and a working access path before cataloging. |
| **vaakili.com** (వాకిలి, Telugu literary monthly webzine) | real archival content, years 2012-2018 only | **Parked** | **N/A** | Assessed 2027-01-01. HTTPS cert is broken (expired 2022), but plain HTTP still serves a real WordPress-based literary magazine (poetry, stories, articles, book reviews, interviews). Content-date analysis shows activity clustering 2012-2018 with nothing after — the magazine appears to have stopped publishing and the site has sat dormant/unmaintained for roughly 9 years. Worth a one-time archive grab if someone wants to preserve 2012-2018 content, but not an ongoing source; not pursuing proactively. |
| **kathanilayam.com full-scale harvest** (beyond the gateway entry now in the Included table above) | est. 90,000-110,000+ individual stories | **Evaluating** | **Unknown** | Moved to a single gateway entry 2027-01-01 (see Included table) so it's at least discoverable. Still open: whether to ever explode this into individual story entries — full-scale, a curated subset, or leave as-is — given it would be 4-5x the entire current catalog. |
| **sanchika.com full-scale harvest** (beyond the gateway entry now in the Included table above) | est. ~20,381 posts | **Evaluating** | **Unknown** | Moved to a single gateway entry 2027-01-01 (see Included table) so it's at least discoverable. Still open: whether to harvest post-by-post — full-scale, a curated subset, or leave as-is. Terms of use not yet checked either way. |

## Known reference: other Telugu/Indic NLP corpora

Not sources we link to — noted here only as a cross-check on what other groups already
treat as usable Telugu text, in case it suggests overlooked legitimate sources or
overlooked rights questions.

- **AI4Bharat's Sangraha** (Hugging Face `ai4bharat/sangraha`) — a 251B-token, 22-language
  corpus built from three tiers: "Verified" (human-verified scraped websites, OCR'd Indic
  PDFs — mostly sourced from Internet Archive, and transcribed audio/video), "Unverified"
  (existing multilingual corpora filtered by perplexity scoring), and "Synthetic" (English
  Wikimedia machine-translated into Indic languages). No published per-domain breakdown for
  Telugu specifically was found in this pass — the IndicLLMSuite GitHub repo or the ACL 2024
  paper would be the next place to check for that level of detail.
- **AI4Bharat's IndicCorp v2** (Hugging Face, `tel_Telu` subset) — built by scraping
  "thousands of web sources, mainly news, magazines, and books," shuffled and deduplicated,
  released CC-0. Same gap: no specific domain list surfaced yet.
- Neither corpus's methodology paper was read in full this pass — this section should be
  treated as a starting pointer, not a completed comparison.

## What "Clear" actually requires, as a checklist

For any source to move from "Unknown" to genuinely AI-training-ready, each of these needs a
yes:

1. Is the original work itself out of copyright (public domain), or
2. Does the current rightsholder (author, publisher, estate, or an organization with
   authority to grant it) give explicit permission for AI training use, and
3. Do we have that permission in a form we can point to later (an email, a published
   license, a signed agreement) — not just a verbal understanding.

Most of the "Unknown (default)" rows above fail step 3 today even where step 1 or 2 might
actually hold — nobody has asked yet.

## Suggested next steps, roughly in order of effort-to-value

1. **Send the Room to Read outreach** (drafted 2027-01-01) — good content, needs one email.
2. **Close the loop with Prof. Rao Vemuri on his own works** — lowest-effort, highest-
   certainty full-text acquisition available. Needs one more email/conversation.
3. **Reach out to Vanguri Foundation and koumudi.net** — likely single points of contact,
   simpler than per-author outreach.
4. **maganti.org** — resume outreach once Rao Vemuri responds about introducing Vamsi Mohan.
5. **eemaata.com and Saaranga** — hardest: many individual contributing authors rather than
   one rightsholder, though each has a single editorial team worth asking about a blanket
   approach before going author-by-author.
6. **Decide whether to expand kathanilayam.com/sanchika.com beyond their gateway
   entries** — both turned out to be scale outliers (~90-110k and ~20k items
   respectively); each now has one discoverable catalog row, but full-scale or
   curated-subset harvesting is still an open call.
7. **Harvest the TTD Sapthagiri/Bala Sapthagiri magazine archives** (636 issues) — the main
   Telugu ePublications shelf (797 items) was harvested and included 2027-01-01; the
   magazine back-issue archives were deferred given the site's extended unreliability
   during that session.
8. **Resolve SCERT Telangana access** — looks genuinely valuable (~10 Telugu-reader
   volumes) but was unreachable to scripted fetches 2027-01-01; needs a manual/interactive
   check or direct outreach rather than further automated attempts.

## Maintenance note

This file should be regenerated/updated whenever a source's status changes materially (an
outreach reply comes in, a new source is added or rejected, a block of items gets
individually recleared). The authoritative per-item data always lives in `rights_status` +
`provenance` on each catalog entry; this file is a rollup for planning, not a second source
of truth — if the two ever disagree, trust the per-item data and fix this file.
