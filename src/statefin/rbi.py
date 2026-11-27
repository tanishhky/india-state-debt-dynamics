"""Readers for RBI state-finance spreadsheets.

Two RBI publications are used:

* State Finances: A Study of Budgets of 2025-26 (released 23 Jan 2026), "sf_*" files.
* Handbook of Statistics on Indian States 2024-25 (released 11 Dec 2025), "hb_*" files.

Every table is reduced to one long frame with the columns
``state, period, vintage, item, value``:

* ``period`` is a fiscal year label such as ``"2023-24"``, or ``"Mar-2024"`` for
  end-March stocks.
* ``vintage`` is ``"A"`` (accounts, i.e. audited outturn), ``"RE"`` (revised
  estimate), ``"BE"`` (budget estimate) or ``"EST"`` (GSDP and other national
  accounts figures, which RBI does not tag).
* ``item`` names the variable when a statement carries several per year.
"""
from __future__ import annotations

import re
from pathlib import Path

import numpy as np
import openpyxl
import pandas as pd

RAW = Path(__file__).resolve().parents[2] / "data" / "raw"

ALIASES = {
    "jammu & kashmir": "Jammu and Kashmir",
    "delhi": "NCT Delhi",
    "nct of delhi": "NCT Delhi",
    "all states and uts": "All States and UTs",
    "all states": "All States and UTs",
    "pondicherry": "Puducherry",
    "orissa": "Odisha",
}

# The 28 states and 3 legislature UTs that RBI's State Finances report covers.
STATES_31 = [
    "Andhra Pradesh", "Arunachal Pradesh", "Assam", "Bihar", "Chhattisgarh", "Goa",
    "Gujarat", "Haryana", "Himachal Pradesh", "Jharkhand", "Karnataka", "Kerala",
    "Madhya Pradesh", "Maharashtra", "Manipur", "Meghalaya", "Mizoram", "Nagaland",
    "Odisha", "Punjab", "Rajasthan", "Sikkim", "Tamil Nadu", "Telangana", "Tripura",
    "Uttar Pradesh", "Uttarakhand", "West Bengal", "Jammu and Kashmir", "NCT Delhi",
    "Puducherry",
]

# RBI's own grouping: North-Eastern and Himalayan States (special category).
NE_HIMALAYAN = {
    "Arunachal Pradesh", "Assam", "Himachal Pradesh", "Manipur", "Meghalaya",
    "Mizoram", "Nagaland", "Sikkim", "Tripura", "Uttarakhand", "Jammu and Kashmir",
}
UTS = {"NCT Delhi", "Puducherry", "Jammu and Kashmir"}

_YEAR = re.compile(r"(?P<fy>(?:19|20)\d{2}-\d{2})")
_MARCH = re.compile(r"^(?P<y>(?:19|20)\d{2})(?:\s*\((?P<tag>RE|BE)\))?$")


def canonical_state(label) -> str | None:
    """Map an RBI row label to a canonical state name, or None for non-state rows."""
    if not isinstance(label, str):
        return None
    s = re.sub(r"^\s*\d+\.\s*", "", label)          # "1. Andhra Pradesh"
    s = re.sub(r"[#*$@]+", "", s).strip()           # footnote marks
    s = re.sub(r"\s+", " ", s)
    key = s.lower()
    if key in ALIASES:
        return ALIASES[key]
    for st in STATES_31:
        if key == st.lower():
            return st
    return s if s and len(s) < 45 and not re.match(r"(note|source|\(|\d)", key) else None


def parse_vintage(text: str) -> str:
    t = text.upper()
    if "BUDGET" in t or "(BE" in t:
        return "BE"
    if "REVISED" in t or "(RE" in t:
        return "RE"
    if "ACCOUNT" in t or "(A)" in t:
        return "A"
    return "A"


def _cell_text(v) -> str:
    if v is None:
        return ""
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    return re.sub(r"\s+", " ", str(v)).strip()


def _to_number(v):
    if v is None:
        return np.nan
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v).strip().replace(",", "")
    if s in {"", "-", "–", "—", "..", "NA", "N.A.", "n.a."}:
        return np.nan
    try:
        return float(s)
    except ValueError:
        return np.nan


def _sheet_records(ws, default_vintage: str) -> list[dict]:
    rows = [list(r) for r in ws.iter_rows(values_only=True)]
    # header row: the one whose label cell starts with "State" (or "Year")
    hdr_i = None
    for i, r in enumerate(rows[:12]):
        lab = _cell_text(r[1] if len(r) > 1 else None) or _cell_text(r[0])
        if re.match(r"(state\s*/|state/|year$)", lab.lower()):
            hdr_i = i
            break
    if hdr_i is None:
        return []
    # header block runs until the first row that carries a state label and numbers
    first_data = None
    for j in range(hdr_i + 1, min(hdr_i + 9, len(rows))):
        if canonical_state(rows[j][1] if len(rows[j]) > 1 else None) and any(
            isinstance(c, (int, float)) and not isinstance(c, bool) for c in rows[j][2:]
        ):
            first_data = j
            break
    if first_data is None:
        return []
    width = max(len(r) for r in rows)
    header_rows = [r + [None] * (width - len(r)) for r in rows[hdr_i:first_data]]
    # drop the "1 | 2 | 3" column-number row
    header_rows = [
        r for r in header_rows
        if not all(isinstance(c, (int, float)) or c is None for c in r[2:]) or
        any(_MARCH.match(_cell_text(c)) for c in r[2:] if c is not None)
    ]
    # forward-fill each header row across merged cells
    filled = []
    for r in header_rows:
        out, last = [], ""
        for k, c in enumerate(r):
            t = _cell_text(c)
            if k >= 2 and not t:
                t = last
            last = t if k >= 2 else last
            out.append(t)
        filled.append(out)

    recs = []
    for r in rows[first_data:]:
        r = r + [None] * (width - len(r))
        st = canonical_state(r[1]) or canonical_state(r[0])
        if not st:
            continue
        for k in range(2, width):
            val = _to_number(r[k])
            if np.isnan(val):
                continue
            labels = [fr[k] for fr in filled if fr[k] and not fr[k].lower().startswith(("state", "base:"))]
            if not labels:
                continue
            period, vintage, item = None, None, []
            for lab in labels:
                m = _YEAR.search(lab)
                mm = _MARCH.match(lab)
                if m and period is None:
                    period, vintage = m.group("fy"), parse_vintage(lab)
                elif mm and period is None:
                    period, vintage = f"Mar-{mm.group('y')}", mm.group("tag") or "A"
                elif not re.fullmatch(r"(Col\..*|Variation.*|\d+|[\d\s=+\-–()./]+)", lab):
                    item.append(lab)
            if period is None:
                continue
            if "Variation" in " ".join(labels):
                continue
            recs.append(dict(state=st, period=period,
                             vintage=vintage if vintage != "A" or default_vintage == "A" else default_vintage,
                             item=" / ".join(dict.fromkeys(item)) or "value", value=val))
    return recs


def read_table(name: str, default_vintage: str = "A") -> pd.DataFrame:
    """Read every sheet of one RBI workbook into the long format described above."""
    wb = openpyxl.load_workbook(RAW / name, data_only=True, read_only=True)
    recs = []
    for ws in wb.worksheets:
        recs += _sheet_records(ws, default_vintage)
    df = pd.DataFrame(recs, columns=["state", "period", "vintage", "item", "value"])
    return df.drop_duplicates(["state", "period", "vintage", "item"], keep="first").reset_index(drop=True)


def wide(df: pd.DataFrame, item: str | None = None, vintage: str | None = None) -> pd.DataFrame:
    """Pivot a long frame to state x period for one item and vintage."""
    d = df
    if item is not None:
        d = d[d["item"] == item]
    if vintage is not None:
        d = d[d["vintage"] == vintage]
    return d.pivot_table(index="state", columns="period", values="value", aggfunc="first")
