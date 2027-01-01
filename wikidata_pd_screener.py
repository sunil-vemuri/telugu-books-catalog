#!/usr/bin/env python3
"""Deterministic (zero-LLM) public-domain screener for historical Telugu catalog entries.

Queries Wikidata's public SPARQL endpoint for each unique author name across the
catalog's historical Internet Archive sources (DLI, Pre-1924, Bharati), looking for a
matching human entity with a recorded date of death. Flags books whose matched
author died before 1966 (India's author's-life-plus-60-years copyright term would
have expired by 2026) as REVIEW CANDIDATES for reclassifying rights_status to
confirmed-open.

This script makes NO changes to external_books.json. It only writes a reviewable
candidate list -- a human must verify each match (author-name collisions are common)
before any rights_status is actually changed.

Usage:
    .venv/bin/python3 wikidata_pd_screener.py
"""
import json
import time
import urllib.request
import urllib.parse
import urllib.error

ROOT = "/Users/vemuri/code/telugu-books-catalog"
TARGET_SOURCES = {"Internet Archive (DLI)", "Internet Archive (Pre-1924)", "Internet Archive (Bharati)"}
SPARQL_ENDPOINT = "https://query.wikidata.org/sparql"
USER_AGENT = "TeluguBooksCatalogPDScreener/1.0 (https://sunil-vemuri.github.io/telugu-books-catalog/; research use)"
BATCH_SIZE = 40
CUTOFF_YEAR = 1966  # death before this year -> India's death+60 term has expired as of 2026
REQUEST_DELAY_SEC = 1.5

OUT_DIR = f"{ROOT}/_staging/ingest/review"
OUT_JSON = f"{OUT_DIR}/wikidata_pd_candidates.json"
OUT_CSV = f"{OUT_DIR}/wikidata_pd_candidates.csv"


def load_target_books():
    eb = json.load(open(f"{ROOT}/external_books.json", encoding="utf-8"))
    books = eb["books"]
    descs = eb["descriptions"]
    target = []
    for b in books:
        if b.get("source_label") not in TARGET_SOURCES:
            continue
        d = descs.get(str(b["catalog_no"]), {})
        author_en = (d.get("author_en") or "").strip()
        if not author_en:
            continue
        target.append({
            "catalog_no": b["catalog_no"],
            "english_title": b.get("english_title", ""),
            "telugu_title": b.get("telugu_title", ""),
            "source_label": b.get("source_label", ""),
            "author_en": author_en,
            "current_rights_status": d.get("rights_status", ""),
        })
    return target


def sparql_query(query):
    url = SPARQL_ENDPOINT + "?" + urllib.parse.urlencode({"query": query, "format": "json"})
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/sparql-results+json"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.loads(resp.read().decode("utf-8"))


def build_query(names_batch):
    values = " ".join(f'"{n}"@en' for n in names_batch)
    # Exact-string match only (no fuzzy/LLM matching) against both the primary
    # English label and any alternate English labels, since Wikidata entries for
    # older Telugu authors often carry historical-spelling variants as altLabels.
    return f"""
SELECT ?name ?person ?personLabel ?death ?occupationLabel WHERE {{
  VALUES ?name {{ {values} }}
  {{ ?person rdfs:label ?name. }} UNION {{ ?person skos:altLabel ?name. }}
  ?person wdt:P31 wd:Q5.
  OPTIONAL {{ ?person wdt:P570 ?death. }}
  OPTIONAL {{ ?person wdt:P106 ?occupation. }}
  SERVICE wikibase:label {{ bd:serviceParam wikibase:language "en". }}
}}
"""


def query_authors(unique_names):
    names = sorted(unique_names)
    results = {}  # name -> list of {qid, label, death_year, occupation}
    batches = [names[i:i + BATCH_SIZE] for i in range(0, len(names), BATCH_SIZE)]
    print(f"Querying Wikidata for {len(names)} unique author names in {len(batches)} batches...")
    for i, batch in enumerate(batches):
        try:
            data = sparql_query(build_query(batch))
        except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError) as e:
            print(f"  batch {i+1}/{len(batches)}: ERROR {e} -- skipping batch")
            time.sleep(REQUEST_DELAY_SEC)
            continue

        by_qid = {}  # (name, qid) -> merged match dict, to dedupe multi-occupation rows
        for row in data.get("results", {}).get("bindings", []):
            name = row["name"]["value"]
            qid = row["person"]["value"].rsplit("/", 1)[-1]
            label = row.get("personLabel", {}).get("value", "")
            death_raw = row.get("death", {}).get("value", "")
            occupation = row.get("occupationLabel", {}).get("value", "")
            death_year = None
            if death_raw:
                try:
                    death_year = int(death_raw[:4])
                except ValueError:
                    pass
            key = (name, qid)
            if key not in by_qid:
                by_qid[key] = {"qid": qid, "label": label, "death_year": death_year, "occupations": set()}
            if occupation:
                by_qid[key]["occupations"].add(occupation)

        for (name, qid), match in by_qid.items():
            match["occupation"] = "; ".join(sorted(match.pop("occupations")))
            results.setdefault(name, []).append(match)
        print(f"  batch {i+1}/{len(batches)}: {len(batch)} names queried, "
              f"{sum(1 for n in batch if n in results)} with at least one match so far")
        time.sleep(REQUEST_DELAY_SEC)
    return results


def main():
    target = load_target_books()
    print(f"Target books (historical IA sources with a known author): {len(target)}")

    unique_names = {b["author_en"] for b in target}
    print(f"Unique author_en names to look up: {len(unique_names)}")

    wikidata_matches = query_authors(unique_names)

    candidates = []
    for b in target:
        matches = wikidata_matches.get(b["author_en"], [])
        if not matches:
            continue
        for m in matches:
            pd_candidate = m["death_year"] is not None and m["death_year"] < CUTOFF_YEAR
            candidates.append({
                **b,
                "wikidata_qid": m["qid"],
                "wikidata_label": m["label"],
                "wikidata_death_year": m["death_year"],
                "wikidata_occupation": m["occupation"],
                "pd_candidate_pre_1966": pd_candidate,
                "note": ("REVIEW: matched by exact English label only -- name collisions are common; "
                         "verify this is the correct person before changing rights_status.")
            })

    pd_candidates = [c for c in candidates if c["pd_candidate_pre_1966"]]
    print(f"\nTotal author-match rows: {len(candidates)}")
    print(f"Rows flagged as pre-1966 PD candidates: {len(pd_candidates)}")
    print(f"Distinct catalog_no flagged: {len(set(c['catalog_no'] for c in pd_candidates))}")

    import os
    os.makedirs(OUT_DIR, exist_ok=True)
    json.dump(candidates, open(OUT_JSON, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    import csv
    fieldnames = ["catalog_no", "english_title", "telugu_title", "source_label", "author_en",
                  "current_rights_status", "wikidata_qid", "wikidata_label", "wikidata_death_year",
                  "wikidata_occupation", "pd_candidate_pre_1966", "note"]
    with open(OUT_CSV, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for c in candidates:
            writer.writerow(c)

    print(f"\nWrote {OUT_JSON}")
    print(f"Wrote {OUT_CSV}")
    print("\nNo rights_status values were changed. Review the candidate list before reclassifying anything.")


if __name__ == "__main__":
    main()
