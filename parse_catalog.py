#!/usr/bin/env python3
"""Parse 3500-FreeTeluguBooks.pdf into deduplicated JSON and CSV catalogs.

Key features:
- Repairs broken ToUnicode CMaps in the PDF's embedded Mallanna Type0 Telugu
  fonts in memory using each font's own OpenType `cmap` and `GSUB` tables,
  then restores canonical Telugu Unicode syllable ordering.
- Uses PyMuPDF table detection (`find_tables`) plus single-row continuation
  recovery (for pages where a 1-row continuation sits at y=0 above a new
  category heading) so column-shift differences across sections are handled
  automatically.
- Assigns text at the character level (`rawdict`) against exact column
  boundaries to prevent long Telugu titles from bleeding into the English
  title column.
- Deduplicates by Google Drive file ID and writes `telugu_books_catalog.json`
  and `telugu_books_catalog.csv` (utf-8-sig).
"""

from __future__ import annotations

import json
import re
import struct
from collections import Counter
from pathlib import Path
from typing import Any

import pandas as pd
import pymupdf

PROJECT_DIR = Path(__file__).resolve().parent
PDF_PATH = PROJECT_DIR / "3500-FreeTeluguBooks.pdf"
JSON_OUT = PROJECT_DIR / "telugu_books_catalog.json"
CSV_OUT = PROJECT_DIR / "telugu_books_catalog.csv"

DRIVE_ID_RE = re.compile(
    r"drive\.google\.com/(?:file/d/|open\?id=|uc\?(?:[^#]*&)?id=)([A-Za-z0-9_-]{10,})"
)

# Canonical Telugu Unicode reordering regexes
TELUGU_VOWEL_SIGNS = "\u0c3e\u0c3f\u0c40\u0c41\u0c42\u0c43\u0c44\u0c46\u0c47\u0c48\u0c4a\u0c4b\u0c4c"
TELUGU_CONSONANTS = "\u0c15-\u0c39"
RE_VOWEL_BEFORE_SUB = re.compile(
    rf"([{TELUGU_VOWEL_SIGNS}])((?:\u0c4d[{TELUGU_CONSONANTS}])+)"
)
RE_AI_SPLIT = re.compile(rf"\u0c46((?:\u0c4d[{TELUGU_CONSONANTS}])*)\u0c56")

# Base Telugu GID mapping in Mallanna (for vowel signs / consonants subsetted out of cmap)
MALLANNA_TELUGU_BASE_GIDS: dict[int, str] = {
    0x6F: "\u0c01", 0x70: "\u0c02", 0x71: "\u0c03",
    0x72: "\u0c05", 0x73: "\u0c06", 0x74: "\u0c07", 0x75: "\u0c08",
    0x76: "\u0c09", 0x77: "\u0c0a", 0x78: "\u0c0b", 0x79: "\u0c0c",
    0x7A: "\u0c0e", 0x7B: "\u0c0f", 0x7C: "\u0c10",
    0x7D: "\u0c12", 0x7E: "\u0c13", 0x7F: "\u0c14",
    0x80: "\u0c15", 0x81: "\u0c16", 0x82: "\u0c17", 0x83: "\u0c18", 0x84: "\u0c19",
    0x85: "\u0c1a", 0x86: "\u0c1b", 0x87: "\u0c1c", 0x88: "\u0c1d", 0x89: "\u0c1e",
    0x8A: "\u0c1f", 0x8B: "\u0c20", 0x8C: "\u0c21", 0x8D: "\u0c22", 0x8E: "\u0c23",
    0x8F: "\u0c24", 0x90: "\u0c25", 0x91: "\u0c26", 0x92: "\u0c27", 0x93: "\u0c28",
    0x94: "\u0c2a", 0x95: "\u0c2b", 0x96: "\u0c2c", 0x97: "\u0c2d", 0x98: "\u0c2e",
    0x99: "\u0c2f", 0x9A: "\u0c30", 0x9B: "\u0c31", 0x9C: "\u0c32", 0x9D: "\u0c33",
    0x9E: "\u0c34", 0x9F: "\u0c35", 0xA0: "\u0c36", 0xA1: "\u0c37", 0xA2: "\u0c38",
    0xA3: "\u0c39", 0xA4: "\u0c3d",
    0xA5: "\u0c3e", 0xA6: "\u0c3f", 0xA7: "\u0c40", 0xA8: "\u0c41", 0xA9: "\u0c42",
    0xAA: "\u0c43", 0xAB: "\u0c44", 0xAC: "\u0c46", 0xAD: "\u0c47", 0xAE: "\u0c48",
    0xAF: "\u0c4a", 0xB0: "\u0c4b", 0xB1: "\u0c4c", 0xB2: "\u0c4d",
    0xB3: "\u0c55", 0xB4: "\u0c56",
}

# English translations for the 34 Telugu catalog categories
CATEGORY_EN_MAP: dict[str, str] = {
    "జ్ఞాన యోగం": "Jnana Yoga",
    "భక్తి యోగం": "Bhakti Yoga",
    "గురువులు": "Gurus",
    "ఉప వేదాలు": "Upavedas",
    "ధర్మము": "Dharma",
    "వేదాంగాలు": "Vedangas",
    "కవులు": "Poets",
    "రామాయణం": "Ramayana",
    "కథలు": "Stories",
    "కీర్తనలు": "Keerthanas (Devotional Songs)",
    "జీవిత చరిత్ర": "Biographies",
    "వేదములు": "Vedas",
    "సామాజిక అవగాహన": "Social Awareness",
    "భాగవతము": "Bhagavatam",
    "దేవిదేవతలు": "Deities",
    "విజ్ఞానము": "Science & Knowledge",
    "భగవద్గీత": "Bhagavad Gita",
    "మహిళలు": "Women",
    "మహాభారతం": "Mahabharata",
    "శతకాలు": "Shatakalu (Century Verses)",
    "గేయాలు": "Songs & Lyrics",
    "చరిత్ర": "History",
    "ఉపనిషత్తులు": "Upanishads",
    "సూక్తులు": "Quotes & Aphorisms",
    "పురాణములు": "Puranas",
    "నాటకాలు": "Dramas & Plays",
    "భక్తులు": "Devotees",
    "ఉప వేదాంగాలు": "Upavedangas",
    "కర్మ యోగం": "Karma Yoga",
    "రాజ యోగం": "Raja Yoga",
    "వ్యక్తిత్వ వికాసం": "Personality Development",
    "పిల్లలు": "Children",
    "కావ్యాలు": "Poetry & Classics (Kavyalu)",
    "గీతలు": "Gitas",
}


def _sfnt_tables(data: bytes) -> dict[str, tuple[int, int]]:
    _, num_tables = struct.unpack(">IH", data[:6])
    out: dict[str, tuple[int, int]] = {}
    for i in range(num_tables):
        tag, _, off, ln = struct.unpack(">4sIII", data[12 + i * 16 : 28 + i * 16])
        out[tag.decode("ascii", errors="replace")] = (off, ln)
    return out


def _parse_cmap_fmt4(data: bytes, coff: int) -> dict[int, str]:
    _, nsub = struct.unpack(">HH", data[coff : coff + 4])
    gid_to_cp: dict[int, str] = {}
    for j in range(nsub):
        pid, eid, soff = struct.unpack(">HHI", data[coff + 4 + j * 8 : coff + 12 + j * 8])
        if pid == 3 and eid == 1:
            pos = coff + soff
            fmt, _, _, seg_count_x2 = struct.unpack(">HHHH", data[pos : pos + 8])
            if fmt != 4:
                continue
            seg_count = seg_count_x2 // 2
            end_codes = struct.unpack(f">{seg_count}H", data[pos + 14 : pos + 14 + seg_count * 2])
            start_codes = struct.unpack(
                f">{seg_count}H", data[pos + 16 + seg_count * 2 : pos + 16 + seg_count * 4]
            )
            id_deltas = struct.unpack(
                f">{seg_count}h", data[pos + 16 + seg_count * 4 : pos + 16 + seg_count * 6]
            )
            id_ro_pos = pos + 16 + seg_count * 6
            id_range_offsets = struct.unpack(
                f">{seg_count}H", data[id_ro_pos : id_ro_pos + seg_count * 2]
            )
            for s in range(seg_count):
                sc, ec, delta, ro = start_codes[s], end_codes[s], id_deltas[s], id_range_offsets[s]
                if sc == 0xFFFF:
                    continue
                for cp in range(sc, ec + 1):
                    if ro == 0:
                        gid = (cp + delta) & 0xFFFF
                    else:
                        loc = id_ro_pos + s * 2 + ro + (cp - sc) * 2
                        gid = struct.unpack(">H", data[loc : loc + 2])[0]
                        if gid != 0:
                            gid = (gid + delta) & 0xFFFF
                    if gid != 0 and gid not in gid_to_cp:
                        gid_to_cp[gid] = chr(cp)
    return gid_to_cp


def _parse_coverage(data: bytes, off: int) -> list[int]:
    fmt, cnt = struct.unpack(">HH", data[off : off + 4])
    if fmt == 1:
        return list(struct.unpack(f">{cnt}H", data[off + 4 : off + 4 + cnt * 2]))
    if fmt == 2:
        gids: list[int] = []
        for i in range(cnt):
            s, e, _ = struct.unpack(">HHH", data[off + 4 + i * 6 : off + 10 + i * 6])
            gids.extend(range(s, e + 1))
        return gids
    return []


def _build_mallanna_gid_map(ttf: bytes) -> dict[int, str]:
    tables = _sfnt_tables(ttf)
    if "cmap" not in tables or "GSUB" not in tables:
        return {}

    gid_str = _parse_cmap_fmt4(ttf, tables["cmap"][0])
    gid_str.update(MALLANNA_TELUGU_BASE_GIDS)

    goff = tables["GSUB"][0]
    _, _, _, _, lookup_off = struct.unpack(">HHHHH", ttf[goff : goff + 10])
    ll_pos = goff + lookup_off
    lcnt = struct.unpack(">H", ttf[ll_pos : ll_pos + 2])[0]
    loffs = struct.unpack(f">{lcnt}H", ttf[ll_pos + 2 : ll_pos + 2 + lcnt * 2])

    lookups: dict[int, tuple[int, list[Any]]] = {}
    for li, loff in enumerate(loffs):
        lp = ll_pos + loff
        ltype, _, scnt = struct.unpack(">HHH", ttf[lp : lp + 6])
        soffs = struct.unpack(f">{scnt}H", ttf[lp + 6 : lp + 6 + scnt * 2])
        lrules: list[Any] = []
        for soff in soffs:
            sp = lp + soff
            if ltype == 1:
                fmt, cov_off = struct.unpack(">HH", ttf[sp : sp + 4])
                cov = _parse_coverage(ttf, sp + cov_off)
                if fmt == 1:
                    delta = struct.unpack(">h", ttf[sp + 4 : sp + 6])[0]
                    for g in cov:
                        lrules.append((g, (g + delta) & 0xFFFF))
                else:
                    gcnt = struct.unpack(">H", ttf[sp + 4 : sp + 6])[0]
                    subs = struct.unpack(f">{gcnt}H", ttf[sp + 6 : sp + 6 + gcnt * 2])
                    for g, sg in zip(cov, subs):
                        lrules.append((g, sg))
            elif ltype == 2:
                _, cov_off, seqcnt = struct.unpack(">HHH", ttf[sp : sp + 6])
                cov = _parse_coverage(ttf, sp + cov_off)
                seqoffs = struct.unpack(f">{seqcnt}H", ttf[sp + 6 : sp + 6 + seqcnt * 2])
                for g, seqoff in zip(cov, seqoffs):
                    seqp = sp + seqoff
                    gcnt = struct.unpack(">H", ttf[seqp : seqp + 2])[0]
                    outs = struct.unpack(f">{gcnt}H", ttf[seqp + 2 : seqp + 2 + gcnt * 2])
                    lrules.append((g, outs))
            elif ltype == 4:
                _, cov_off, lscnt = struct.unpack(">HHH", ttf[sp : sp + 6])
                cov = _parse_coverage(ttf, sp + cov_off)
                lsoffs = struct.unpack(f">{lscnt}H", ttf[sp + 6 : sp + 6 + lscnt * 2])
                for first_g, lsoff in zip(cov, lsoffs):
                    lsp = sp + lsoff
                    ligcnt = struct.unpack(">H", ttf[lsp : lsp + 2])[0]
                    ligoffs = struct.unpack(f">{ligcnt}H", ttf[lsp + 2 : lsp + 2 + ligcnt * 2])
                    for ligoff in ligoffs:
                        lgp = lsp + ligoff
                        lig_gid, comp_cnt = struct.unpack(">HH", ttf[lgp : lgp + 4])
                        comps = (first_g,) + struct.unpack(
                            f">{comp_cnt - 1}H", ttf[lgp + 4 : lgp + 4 + (comp_cnt - 1) * 2]
                        )
                        lrules.append((comps, lig_gid))
        lookups[li] = (ltype, lrules)

    # Lookup 1 (blwf): (C, virama) -> subscript C (in Unicode after base C: virama + C)
    if 1 in lookups:
        for comps, g_out in lookups[1][1]:
            c_gid, v_gid = comps
            if c_gid in gid_str and v_gid == 0xB2:
                gid_str[g_out] = "\u0c4d" + gid_str[c_gid]
    # Lookup 3 (blwf): compound subscript (sub_ka, sub_sha)
    if 3 in lookups:
        for comps, g_out in lookups[3][1]:
            if all(c in gid_str for c in comps):
                gid_str[g_out] = "".join(gid_str[c] for c in comps)
    # Lookup 12 (abvs): (C, virama) -> halant form C + virama
    if 12 in lookups:
        for comps, g_out in lookups[12][1]:
            if all(c in gid_str for c in comps):
                gid_str[g_out] = "".join(gid_str[c] for c in comps)
    # Lookup 19 (MultipleSubst): C -> [C_e, ai_mark]
    if 19 in lookups:
        for g_in, outs in lookups[19][1]:
            if g_in in gid_str and len(outs) == 2 and outs[1] == 0xB4:
                gid_str[outs[0]] = gid_str[g_in] + "\u0c46"

    # Lookup 24: consumed ra-vattu placeholder; Lookup 20: alternate ai length mark
    gid_str[0x0002] = ""
    gid_str[0x027E] = "\u0c56"

    # Lookup 0 (akhn): canonical Telugu clusters (ksha+V, stri, shtri)
    if 0 in lookups:
        for comps, g_out in lookups[0][1]:
            if g_out in gid_str:
                continue
            vals = [gid_str[c] for c in comps if c in gid_str]
            if len(vals) != len(comps):
                continue
            if comps[0] == 0x80 and comps[-2] == 0xA1 and comps[-1] == 0xB2:
                mid = "".join(vals[1:-2])
                if mid == "\u0c46\u0c56":
                    mid = "\u0c48"
                gid_str[g_out] = "\u0c15\u0c4d\u0c37" + mid
            elif comps == (0xA2, 0x8F, 0x9A, 0xA7):
                gid_str[g_out] = "\u0c38\u0c4d\u0c24\u0c4d\u0c30\u0c40"
            elif comps == (0xA1, 0x8A, 0x9A, 0xA7):
                gid_str[g_out] = "\u0c37\u0c4d\u0c1f\u0c4d\u0c30\u0c40"

    # Iteratively resolve remaining Type 4 ligatures and Type 1 single-subst alternates
    for _ in range(10):
        changed = 0
        for li in (4, 7, 8, 10, 11, 16, 2, 0):
            if li not in lookups:
                continue
            for comps, g_out in lookups[li][1]:
                if g_out not in gid_str and all(c in gid_str for c in comps):
                    gid_str[g_out] = "".join(gid_str[c] for c in comps)
                    changed += 1
        for li in (17, 20, 21):
            if li not in lookups:
                continue
            for g_in, g_out in lookups[li][1]:
                if g_in in gid_str and g_out not in gid_str:
                    gid_str[g_out] = gid_str[g_in]
                    changed += 1
        if not changed:
            break

    return gid_str


def _build_tounicode_cmap(gid_map: dict[int, str]) -> bytes:
    lines = [
        "/CIDInit /ProcSet findresource begin",
        "12 dict begin",
        "begincmap",
        "/CIDSystemInfo << /Registry (Adobe) /Ordering (UCS) /Supplement 0 >> def",
        "/CMapName /Adobe-Identity-UCS def",
        "/CMapType 2 def",
        "1 begincodespacerange",
        "<0000> <FFFF>",
        "endcodespacerange",
    ]
    items = sorted((g, s) for g, s in gid_map.items() if g <= 0xFFFF)
    for i in range(0, len(items), 100):
        chunk = items[i : i + 100]
        lines.append(f"{len(chunk)} beginbfchar")
        for g, s in chunk:
            hex_u = "200B" if s == "" else s.encode("utf-16-be").hex().upper()
            lines.append(f"<{g:04X}> <{hex_u}>")
        lines.append("endbfchar")
    lines.extend(["endcmap", "CMapName currentdict /CMap defineresource pop", "end", "end"])
    return "\n".join(lines).encode("ascii")


def patch_mallanna_fonts(doc: pymupdf.Document) -> int:
    """Repair ToUnicode CMaps for all Type0 Mallanna fonts in the document in memory."""
    seen_font_xrefs: set[int] = set()
    patched = 0
    for pno in range(len(doc)):
        for f in doc[pno].get_fonts(full=True):
            xref, _, subtype, basefont = f[0], f[1], f[2], f[3]
            if xref in seen_font_xrefs:
                continue
            seen_font_xrefs.add(xref)
            if subtype != "Type0" or "Mallanna" not in basefont:
                continue
            tu = doc.xref_get_key(xref, "ToUnicode")
            df = doc.xref_get_key(xref, "DescendantFonts")
            if tu[0] != "xref" or df[0] not in ("xref", "array"):
                continue
            tu_xref = int(tu[1].split()[0])
            df_obj = doc.xref_object(int(df[1].split()[0])) if df[0] == "xref" else df[1]
            m = re.search(r"(\d+)\s+0\s+R", df_obj)
            if not m:
                continue
            cid_xref = int(m.group(1))
            fd = doc.xref_get_key(cid_xref, "FontDescriptor")
            if fd[0] != "xref":
                continue
            ff2 = doc.xref_get_key(int(fd[1].split()[0]), "FontFile2")
            if ff2[0] != "xref":
                continue
            ttf_bytes = doc.xref_stream(int(ff2[1].split()[0]))
            gid_map = _build_mallanna_gid_map(ttf_bytes)
            if gid_map:
                doc.update_stream(tu_xref, _build_tounicode_cmap(gid_map))
                patched += 1
    return patched


def normalize_telugu(text: str) -> str:
    """Restore canonical Telugu Unicode syllable ordering and clean spacing."""
    s = text.replace("\u200b", "")
    # Merge split ai matra: ె + optional subscripts + ౖ -> subscripts + ై
    s = RE_AI_SPLIT.sub(lambda m: m.group(1) + "\u0c48", s)
    # Move dependent vowel signs after immediately following subscript conjuncts
    for _ in range(4):
        s2 = RE_VOWEL_BEFORE_SUB.sub(r"\2\1", s)
        if s2 == s:
            break
        s = s2
    s = s.replace("\u0c46\u0c56", "\u0c48")
    # Collapse duplicate viramas if produced by adjacent halant+subscript forms
    s = re.sub(r"\u0c4d{2,}", "\u0c4d", s)
    # Collapse whitespace
    s = re.sub(r"\s+", " ", s).strip()
    return s


def normalize_category(cat: str) -> str:
    """Normalize rare source typos in Telugu category names."""
    cat = normalize_telugu(cat)
    # Fix stray trailing virama on single-row typos like 'జీవిత చరిత్ర్' / 'చరిత్ర్'
    if cat.endswith("\u0c4d"):
        cat = cat[:-1]
    return cat


def extract_drive_id(uri: str) -> str | None:
    m = DRIVE_ID_RE.search(uri)
    return m.group(1) if m else None


def extract_spans_with_coords(
    page: pymupdf.Page,
) -> list[tuple[float, float, float, float, float, str, list[tuple[float, str]]]]:
    """Extract spans in exact logical reading order along with per-char x-centers for boundary splitting."""
    spans_out: list[tuple[float, float, float, float, float, str, list[tuple[float, str]]]] = []
    raw = page.get_text("rawdict")
    for block in raw["blocks"]:
        if block["type"] != 0:
            continue
        for line in block["lines"]:
            l_y0, l_y1 = line["bbox"][1], line["bbox"][3]
            l_cy = (l_y0 + l_y1) / 2.0
            for span in line["spans"]:
                chars = span.get("chars", [])
                if not chars:
                    continue
                sx0, sy0, sx1, sy1 = span["bbox"]
                char_list = [((c["bbox"][0] + c["bbox"][2]) / 2.0, c["c"]) for c in chars]
                text = "".join(c["c"] for c in chars)
                spans_out.append((sx0, sx1, l_y0, l_cy, (sx0 + sx1) / 2.0, text, char_list))
    return spans_out


def extract_row_text_from_cells(
    cells: list[tuple[float, float, float, float]],
    page_spans: list[tuple[float, float, float, float, float, str, list[tuple[float, str]]]],
) -> list[str]:
    """Assign spans to 7 column cells strictly by column boundaries while preserving logical character order."""
    ry0 = min(c[1] for c in cells)
    ry1 = max(c[3] for c in cells)
    col_edges = [(c[0], c[2]) for c in cells]

    # Collect (y0, x0, order_idx, text_piece) per column
    col_buckets: list[list[tuple[float, float, int, str]]] = [[] for _ in range(7)]

    for s_idx, (sx0, sx1, l_y0, l_cy, scx, text, char_list) in enumerate(page_spans):
        if not (ry0 <= l_cy <= ry1):
            continue
        # Fast path: entire span fits within one column (with 2pt margin)
        assigned = False
        for ci, (cx0, cx1) in enumerate(col_edges):
            right_lim = cx1 + 4.0 if ci == 6 else cx1 + 2.0
            if sx0 >= cx0 - 2.0 and sx1 <= right_lim:
                col_buckets[ci].append((round(l_y0, 1), sx0, s_idx, text))
                assigned = True
                break
        if assigned:
            continue

        # Straddling span (e.g., long Telugu title touching English column):
        # partition characters by column boundary while preserving exact logical order!
        part_by_col: dict[int, list[str]] = {}
        part_x0: dict[int, float] = {}
        last_ci: int | None = None
        for ch_cx, ch in char_list:
            hit_ci = None
            for ci, (cx0, cx1) in enumerate(col_edges):
                if cx0 <= ch_cx < cx1 or (ci == 6 and cx0 <= ch_cx <= cx1 + 4.0):
                    hit_ci = ci
                    break
            if hit_ci is None:
                hit_ci = last_ci if last_ci is not None else 0
            last_ci = hit_ci
            part_by_col.setdefault(hit_ci, []).append(ch)
            part_x0.setdefault(hit_ci, ch_cx)
        for ci, chs in part_by_col.items():
            piece = "".join(chs)
            if piece.strip():
                col_buckets[ci].append((round(l_y0, 1), part_x0[ci], s_idx, piece))

    col_texts: list[str] = []
    for ci, items in enumerate(col_buckets):
        if not items:
            col_texts.append("")
            continue
        # Group into visual lines (by y0 within 4pt), sort spans left-to-right within each line
        items.sort(key=lambda t: (t[0], t[1], t[2]))
        visual_lines: list[list[tuple[float, int, str]]] = []
        cur_y = items[0][0]
        cur_line: list[tuple[float, int, str]] = []
        for y0, x0, s_idx, piece in items:
            if abs(y0 - cur_y) > 4.0:
                visual_lines.append(cur_line)
                cur_line = [(x0, s_idx, piece)]
                cur_y = y0
            else:
                cur_line.append((x0, s_idx, piece))
        if cur_line:
            visual_lines.append(cur_line)

        line_strs = []
        for vl in visual_lines:
            vl.sort(key=lambda t: (t[0], t[1]))
            line_strs.append("".join(piece for _, _, piece in vl).strip())
        joined = " ".join(s for s in line_strs if s)
        if ci in (1, 2):
            joined = normalize_telugu(joined)
        else:
            joined = re.sub(r"\s+", " ", joined.replace("\u200b", "")).strip()
        col_texts.append(joined)
    return col_texts


def parse_pdf(pdf_path: Path) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    doc = pymupdf.open(pdf_path)
    patched_fonts = patch_mallanna_fonts(doc)

    raw_rows: list[dict[str, Any]] = []
    skipped_no_drive_link: list[dict[str, Any]] = []
    last_col_x: list[tuple[float, float]] | None = None

    for pno in range(len(doc)):
        page = doc[pno]
        drive_links = []
        for lnk in page.get_links():
            uri = lnk.get("uri") or ""
            fid = extract_drive_id(uri)
            if fid:
                drive_links.append((lnk["from"], fid, f"https://drive.google.com/file/d/{fid}/view"))

        if not drive_links:
            continue

        page_spans = extract_spans_with_coords(page)
        tabs = page.find_tables()
        used_links: set[int] = set()

        # Capture previous page's last table columns BEFORE updating for this page
        prev_page_col_x = last_col_x
        page_col_x: list[tuple[float, float]] | None = None
        for t in tabs.tables:
            if t.col_count == 7 and t.rows:
                first_valid = next((r.cells for r in t.rows if all(r.cells)), None)
                if first_valid:
                    if page_col_x is None:
                        page_col_x = [(c[0], c[2]) for c in first_valid]
                    last_col_x = [(c[0], c[2]) for c in first_valid]

        for t in tabs.tables:
            if t.col_count != 7:
                continue
            for r in t.rows:
                if len(r.cells) != 7 or any(c is None for c in r.cells):
                    continue
                cells = [tuple(c) for c in r.cells]
                col_texts = extract_row_text_from_cells(cells, page_spans)

                # Skip header rows
                if col_texts[0].lower() == "no" or "title in telugu" in col_texts[2].lower():
                    continue
                if not any(col_texts[:6]):
                    continue

                ry0, ry1 = cells[0][1], cells[0][3]
                matched = None
                for li, (lrect, fid, furl) in enumerate(drive_links):
                    lcy = (lrect.y0 + lrect.y1) / 2.0
                    if ry0 - 2.0 <= lcy <= ry1 + 2.0:
                        matched = (li, fid, furl)
                        break

                if matched is None:
                    skipped_no_drive_link.append(
                        {"page": pno + 1, "cols": col_texts}
                    )
                    continue

                li, fid, furl = matched
                used_links.add(li)
                raw_rows.append(
                    _build_record(pno + 1, col_texts, fid, furl)
                )

        # Recover any unmatched Drive links (e.g., 1-row continuation at top of page)
        for li, (lrect, fid, furl) in enumerate(drive_links):
            if li in used_links:
                continue
            # Top-of-page continuation belongs to the previous page's last table
            ref_cols = prev_page_col_x if (lrect.y0 < 60.0 and prev_page_col_x) else (page_col_x or last_col_x)
            if not ref_cols:
                continue
            # Build synthetic 7-cell row around link's vertical band
            synth_cells = [(cx0, max(0.0, lrect.y0 - 2.0), cx1, lrect.y1 + 2.0) for cx0, cx1 in ref_cols]
            col_texts = extract_row_text_from_cells(synth_cells, page_spans)
            raw_rows.append(_build_record(pno + 1, col_texts, fid, furl))

    # Sort by PDF reading order (page, catalog_no) before deduplication
    raw_rows.sort(key=lambda r: (r["_page"], r["catalog_no"]))

    seen_ids: set[str] = set()
    deduped: list[dict[str, Any]] = []
    duplicates: list[dict[str, Any]] = []
    for row in raw_rows:
        fid = row["drive_id"]
        clean_row = {k: v for k, v in row.items() if not k.startswith("_")}
        if fid in seen_ids:
            duplicates.append(clean_row)
            continue
        seen_ids.add(fid)
        deduped.append(clean_row)

    # Sort final catalog by catalog_no ascending
    deduped.sort(key=lambda r: r["catalog_no"])

    stats = {
        "pdf_pages": len(doc),
        "patched_mallanna_fonts": patched_fonts,
        "raw_rows_with_drive_link": len(raw_rows),
        "duplicate_drive_ids_removed": len(duplicates),
        "unique_books": len(deduped),
        "skipped_rows_without_drive_link": skipped_no_drive_link,
        "sample_duplicates": duplicates[:5],
    }
    doc.close()
    return deduped, stats


def _build_record(
    page_no: int, col_texts: list[str], drive_id: str, drive_url: str
) -> dict[str, Any]:
    cat_te = normalize_category(col_texts[1])
    cat_en = CATEGORY_EN_MAP.get(cat_te, cat_te)

    cat_num_m = re.search(r"\d+", col_texts[0])
    pages_m = re.search(r"\d+", col_texts[4])
    size_m = re.search(r"\d+(?:\.\d+)?", col_texts[5])

    size_val: float | int | None = None
    if size_m:
        fval = float(size_m.group(0))
        size_val = int(fval) if fval.is_integer() else round(fval, 2)

    return {
        "_page": page_no,
        "catalog_no": int(cat_num_m.group(0)) if cat_num_m else -1,
        "category": cat_te,
        "category_en": cat_en,
        "telugu_title": col_texts[2],
        "english_title": col_texts[3],
        "pages": int(pages_m.group(0)) if pages_m else None,
        "size_mb": size_val,
        "drive_id": drive_id,
        "drive_url": drive_url,
    }


def validate_records(books: list[dict[str, Any]]) -> dict[str, Any]:
    """Run strict column-shift and script-integrity checks."""
    telugu_re = re.compile(r"[\u0c00-\u0c7f]")
    latin_re = re.compile(r"[A-Za-z]")

    issues: dict[str, list[Any]] = {
        "bad_catalog_no": [],
        "missing_category": [],
        "unmapped_category_en": [],
        "empty_telugu_title": [],
        "empty_english_title": [],
        "telugu_in_english_col": [],
        "english_only_in_telugu_col": [],
        "missing_pages": [],
        "missing_size_mb": [],
        "stray_ai_length_mark": [],
        "stray_trailing_virama_in_cat": [],
    }

    for b in books:
        if not isinstance(b["catalog_no"], int) or b["catalog_no"] <= 0:
            issues["bad_catalog_no"].append(b)
        if not b["category"]:
            issues["missing_category"].append(b)
        if b["category"] not in CATEGORY_EN_MAP:
            issues["unmapped_category_en"].append((b["catalog_no"], b["category"]))
        if not b["telugu_title"]:
            issues["empty_telugu_title"].append(b)
        if not b["english_title"]:
            issues["empty_english_title"].append(b)
        if telugu_re.search(b["english_title"]):
            issues["telugu_in_english_col"].append(
                (b["catalog_no"], b["telugu_title"], b["english_title"])
            )
        if b["telugu_title"] and not telugu_re.search(b["telugu_title"]) and latin_re.search(b["telugu_title"]):
            issues["english_only_in_telugu_col"].append(
                (b["catalog_no"], b["telugu_title"], b["english_title"])
            )
        if b["pages"] is None or b["pages"] <= 0:
            issues["missing_pages"].append(b)
        if b["size_mb"] is None or b["size_mb"] < 0:
            issues["missing_size_mb"].append(b)
        if "\u0c56" in b["telugu_title"] or "\u0c56" in b["category"]:
            issues["stray_ai_length_mark"].append((b["catalog_no"], b["telugu_title"]))
        if b["category"].endswith("\u0c4d"):
            issues["stray_trailing_virama_in_cat"].append((b["catalog_no"], b["category"]))

    return issues


def main() -> None:
    if not PDF_PATH.exists():
        raise FileNotFoundError(f"PDF not found at {PDF_PATH}")

    books, stats = parse_pdf(PDF_PATH)
    issues = validate_records(books)

    # Export JSON
    with JSON_OUT.open("w", encoding="utf-8") as f:
        json.dump(books, f, ensure_ascii=False, indent=2)

    # Export CSV (utf-8-sig for clean Excel Telugu display)
    df = pd.DataFrame(books)
    df.to_csv(CSV_OUT, index=False, encoding="utf-8-sig")

    print("=== Parse Summary ===")
    print(f"PDF pages:                 {stats['pdf_pages']}")
    print(f"Patched Mallanna fonts:    {stats['patched_mallanna_fonts']}")
    print(f"Raw Drive-linked rows:     {stats['raw_rows_with_drive_link']}")
    print(f"Duplicate Drive IDs:       {stats['duplicate_drive_ids_removed']}")
    print(f"Unique books exported:     {stats['unique_books']}")
    print(f"Skipped (no Drive link):   {len(stats['skipped_rows_without_drive_link'])}")
    for sk in stats["skipped_rows_without_drive_link"]:
        print(f"  - Page {sk['page']}: {sk['cols']}")

    print("\n=== Validation Checks ===")
    for k, v in issues.items():
        print(f"  {k}: {len(v)}")
        if v:
            for sample in v[:5]:
                print(f"    sample: {sample}")

    cats = Counter((b["category"], b["category_en"]) for b in books)
    print(f"\n=== Categories ({len(cats)}) ===")
    for (cte, cen), cnt in cats.most_common():
        print(f"  {cnt:4d}  {cte}  ({cen})")

    print(f"\nWrote {JSON_OUT.name} ({JSON_OUT.stat().st_size:,} bytes)")
    print(f"Wrote {CSV_OUT.name} ({CSV_OUT.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
