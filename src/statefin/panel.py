"""Assemble a tidy state-year panel of audited outturns (accounts) from the two RBI sources.

Point-in-time rule: the panel only holds *accounts* figures (vintage "A"). Budget and revised
estimates live in separate frames (see ``credibility.py``) and are never mixed into the history.

Timing: fiscal year "2023-24" runs April 2023 to March 2024, so its closing debt is the
end-March 2024 stock ("Mar-2024").
"""
from __future__ import annotations

import pandas as pd

from . import rbi

LAKH_TO_CRORE = 1 / 100.0


def fy_to_march(fy: str) -> str:
    """'2023-24' -> 'Mar-2024'."""
    return f"Mar-{int(fy[:4]) + 1}"


def march_to_fy(m: str) -> str:
    y = int(m[4:])
    return f"{y - 1}-{str(y)[-2:]}"


def _series(df: pd.DataFrame, item: str = "value", vintage: str = "A") -> pd.Series:
    d = df[(df["item"] == item) & (df["vintage"] == vintage)]
    return d.set_index(["state", "period"])["value"]


def load_sources() -> dict[str, pd.DataFrame]:
    est = "EST"
    return {
        "gsdp_cur": rbi.read_table("hb_Table_21.xlsx", est),
        "gsdp_con": rbi.read_table("hb_Table_22.xlsx", est),
        "nsdp_cur": rbi.read_table("hb_Table_23.xlsx", est),
        "pc_nsdp_cur": rbi.read_table("hb_Table_19.xlsx", est),
        "hb_gfd": rbi.read_table("hb_Table_164.xlsx"),
        "hb_rd": rbi.read_table("hb_Table165.xlsx"),
        "hb_pd": rbi.read_table("hb_Table_167.xlsx"),
        "hb_ip": rbi.read_table("hb_Table_170.xlsx"),
        "hb_pension": rbi.read_table("hb_Table_171.xlsx"),
        "hb_co": rbi.read_table("hb_Table_174.xlsx"),
        "hb_otr": rbi.read_table("hb_Table_168.xlsx"),
        "sf_ratios": rbi.read_table("sf_Statement_1.xlsx"),
        "sf_rd": rbi.read_table("sf_Statement_2.xlsx"),
        "sf_gfd": rbi.read_table("sf_Statement_3.xlsx"),
        "sf_decomp": rbi.read_table("sf_Statement_4.xlsx"),
        "sf_ip": rbi.read_table("sf_Statement_13.xlsx"),
        "sf_debt": rbi.read_table("sf_Statement_19.xlsx"),
        "sf_debt_gsdp": rbi.read_table("sf_Statement_20.xlsx"),
        "sf_guarantees": rbi.read_table("sf_Statement_28.xlsx"),
        "sf_receipts_gsdp": rbi.read_table("sf_Statement_33.xlsx"),
        "sf_dev_gsdp": rbi.read_table("sf_Statement_35.xlsx"),
    }


def accounts_panel(src: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """State x fiscal-year panel of accounts data, in Rs crore unless noted."""
    gsdp = _series(src["gsdp_cur"], vintage="EST") * LAKH_TO_CRORE
    rgsdp = _series(src["gsdp_con"], vintage="EST") * LAKH_TO_CRORE

    # Handbook carries accounts to 2022-23; the 2025-26 State Finances report adds 2023-24 accounts.
    gfd = pd.concat([_series(src["hb_gfd"]), _series(src["sf_gfd"], "Surplus(–)/ Deficit(+)")])
    rd = pd.concat([_series(src["hb_rd"]), _series(src["sf_rd"], "Revenue Surplus (–)/ Deficit (+)")])
    ip = pd.concat([_series(src["hb_ip"]), _series(src["sf_ip"], "Gross")])
    co = pd.concat([_series(src["hb_co"]), _series(src["sf_decomp"], "Capital Outlay")])
    pension = _series(src["hb_pension"])
    hb_pd = _series(src["hb_pd"])

    debt = _series(src["sf_debt"])
    debt.index = pd.MultiIndex.from_tuples([(s, march_to_fy(p)) for s, p in debt.index], names=["state", "period"])
    debt_gsdp_rbi = _series(src["sf_debt_gsdp"])
    debt_gsdp_rbi.index = pd.MultiIndex.from_tuples(
        [(s, march_to_fy(p)) for s, p in debt_gsdp_rbi.index], names=["state", "period"])

    p = pd.DataFrame({
        "gsdp": gsdp, "rgsdp": rgsdp, "gfd": gfd, "rd": rd, "ip": ip, "co": co,
        "pension": pension, "pd_rbi": hb_pd, "debt": debt, "debt_gsdp_rbi": debt_gsdp_rbi,
    })
    p.index.names = ["state", "fy"]
    p = p[p.index.get_level_values("state").isin(rbi.STATES_31 + ["All States and UTs"])]
    p["pd"] = p["gfd"] - p["ip"]                     # primary deficit by definition
    p = p.sort_index()
    return _impute_gsdp(p)


def _impute_gsdp(p: pd.DataFrame) -> pd.DataFrame:
    """Fill a missing accounts-year GSDP from RBI's own debt/GSDP ratio, and a missing real GSDP
    from the other states' aggregate deflator. Every filled cell is flagged."""
    p = p.copy()
    p["gsdp_imputed"] = False
    p["rgsdp_imputed"] = False
    fy = p.index.get_level_values("fy")
    st = p.index.get_level_values("state")
    # only on the 2011-12 GSDP base, and only for the 31 states/UTs
    need = (p["gsdp"].isna() & p["debt"].notna() & p["debt_gsdp_rbi"].notna()
            & (fy >= "2011-12") & st.isin(rbi.STATES_31))
    p.loc[need, "gsdp"] = p.loc[need, "debt"] / (p.loc[need, "debt_gsdp_rbi"] / 100.0)
    p.loc[need, "gsdp_imputed"] = True

    states = p[p.index.get_level_values("state").isin(rbi.STATES_31)]
    both = states.dropna(subset=["gsdp", "rgsdp"])
    agg = both[~both["gsdp_imputed"]].groupby(level="fy")[["gsdp", "rgsdp"]].sum()
    defl = agg["gsdp"] / agg["rgsdp"]
    for (st, fy) in p.index[p["rgsdp"].isna() & p["gsdp"].notna()]:
        prev = f"{int(fy[:4]) - 1}-{fy[2:4]}"
        if (st, prev) in p.index and pd.notna(p.loc[(st, prev), "rgsdp"]) and fy in defl and prev in defl:
            nominal_growth = p.loc[(st, fy), "gsdp"] / p.loc[(st, prev), "gsdp"]
            inflation = defl[fy] / defl[prev]
            p.loc[(st, fy), "rgsdp"] = p.loc[(st, prev), "rgsdp"] * nominal_growth / inflation
            p.loc[(st, fy), "rgsdp_imputed"] = True
    return p


AGG_28 = "28 States"


def aggregate(p: pd.DataFrame, members: list[str]) -> pd.DataFrame:
    """Sum the flow and stock columns over member states, year by year, keeping only years where
    every member reports debt, GSDP, GFD and interest (Telangana's pre-2014 debt sits inside
    Andhra Pradesh, so it is allowed to be missing before 2014-15)."""
    cols = ["gsdp", "rgsdp", "gfd", "rd", "ip", "co", "pension", "debt", "pd"]
    sub = p[p.index.get_level_values("state").isin(members)][cols]
    rows = {}
    for fy, g in sub.groupby(level="fy"):
        g = g.droplevel("fy")
        core = g[["gsdp", "debt", "gfd", "ip"]]
        missing = [s for s in members if s not in core.index or core.loc[s].isna().any()]
        if fy < "2014-15":
            missing = [s for s in missing if s != "Telangana" or pd.isna(g.get("debt", pd.Series()).get(s))]
            missing = [s for s in missing if s != "Telangana"]
        if missing:
            continue
        rows[fy] = g.sum(min_count=1)
    out = pd.DataFrame(rows).T
    out.index.name = "fy"
    out["state"] = AGG_28
    return out.reset_index().set_index(["state", "fy"])


def implied_population(src: dict[str, pd.DataFrame], fy: str = "2024-25") -> pd.Series:
    """Population implied by RBI/MoSPI's own per-capita income: NSDP (Rs lakh) / per-capita NSDP (Rs)."""
    nsdp = _series(src["nsdp_cur"], vintage="EST").xs(fy, level="period")
    pc = _series(src["pc_nsdp_cur"], vintage="EST").xs(fy, level="period")
    return (nsdp * 1e5 / pc).rename("population")


def liability_composition(state: str, march_year: int) -> pd.Series:
    """One state's outstanding liabilities by instrument at end-March (Handbook Table 176), Rs crore.
    The table splits each year across a main sheet and a "(Concld.)" sheet."""
    import openpyxl
    wb = openpyxl.load_workbook(rbi.RAW / "hb_Table_176.xlsx", data_only=True, read_only=True)
    out = {}
    for ws in wb.worksheets:
        rows = list(ws.iter_rows(values_only=True))
        title = next((str(c) for r in rows[:3] for c in r if c), "")
        title = title.replace("(Concld.)", "").strip()
        if not title.endswith(f"- {march_year}"):
            continue
        hdr_i = next(i for i, r in enumerate(rows) if r[1] and str(r[1]).startswith("State"))
        hdr = [rbi._cell_text(c) for c in rows[hdr_i]]
        for r in rows[hdr_i + 1:]:
            if rbi.canonical_state(r[1]) == state:
                for h, v in zip(hdr[2:], r[2:]):
                    if h:
                        out[h] = rbi._to_number(v)
    return pd.Series(out, name=f"Mar-{march_year}").fillna(0.0)
