"""How far do states' own budget numbers move before the audited accounts arrive?

Indian state budgets publish three vintages of the same fiscal year:

* BE, the budget estimate, voted around February before the year starts;
* RE, the revised estimate, presented with the next budget about eleven months later;
* A, the accounts, audited by the CAG roughly a year after the year ends.

The 2024-25 Handbook was compiled from the 2024-25 budgets, so it carries 2023-24 RE and
2024-25 BE. The 2025-26 State Finances report carries 2023-24 A and 2024-25 RE. Matching the
two gives two revisions observed in real time:

* 2024-25: BE -> RE (the in-year revision);
* 2023-24: RE -> A (the revision from the latest estimate to the audited outturn).

The data do not contain BE and A for the same year, so the two steps are reported separately
and never chained.
"""
from __future__ import annotations

import pandas as pd

from . import rbi


def _pick(df: pd.DataFrame, item: str, period: str, vintage: str) -> pd.Series:
    d = df[(df["item"] == item) & (df["period"] == period) & (df["vintage"] == vintage)]
    return d.set_index("state")["value"]


def rbi_gsdp(src: dict[str, pd.DataFrame], march: str, vintage: str) -> pd.Series:
    """GSDP implied by RBI's own debt-to-GSDP ratio: debt / (debt/GSDP). Rs crore."""
    debt = _pick(src["sf_debt"], "value", march, vintage)
    ratio = _pick(src["sf_debt_gsdp"], "value", march, vintage)
    return debt / (ratio / 100.0)


def revisions(src: dict[str, pd.DataFrame]) -> pd.DataFrame:
    gfd_item, rd_item = "Surplus(–)/ Deficit(+)", "Revenue Surplus (–)/ Deficit (+)"
    t = pd.DataFrame({
        # 2024-25: BE (Handbook, from the 2024-25 budgets) vs RE (State Finances 2025-26)
        "gfd_be_2425": _pick(src["hb_gfd"], "value", "2024-25", "BE"),
        "gfd_re_2425": _pick(src["sf_gfd"], gfd_item, "2024-25", "RE"),
        "rd_be_2425": _pick(src["hb_rd"], "value", "2024-25", "BE"),
        "rd_re_2425": _pick(src["sf_rd"], rd_item, "2024-25", "RE"),
        "co_be_2425": _pick(src["hb_co"], "value", "2024-25", "BE"),
        "co_re_2425": _pick(src["sf_decomp"], "Capital Outlay", "2024-25", "RE"),
        # 2023-24: RE (Handbook) vs accounts (State Finances 2025-26)
        "gfd_re_2324": _pick(src["hb_gfd"], "value", "2023-24", "RE"),
        "gfd_a_2324": _pick(src["sf_gfd"], gfd_item, "2023-24", "A"),
        "rd_re_2324": _pick(src["hb_rd"], "value", "2023-24", "RE"),
        "rd_a_2324": _pick(src["sf_rd"], rd_item, "2023-24", "A"),
        "co_re_2324": _pick(src["hb_co"], "value", "2023-24", "RE"),
        "co_a_2324": _pick(src["sf_decomp"], "Capital Outlay", "2023-24", "A"),
        "gsdp_2425": rbi_gsdp(src, "Mar-2025", "RE"),
        "gsdp_2324": rbi_gsdp(src, "Mar-2024", "A"),
    })
    t = t.loc[[s for s in rbi.STATES_31 + ["All States and UTs"] if s in t.index]]
    for v in ["gfd", "rd", "co"]:
        t[f"{v}_rev_2425_pp"] = 100 * (t[f"{v}_re_2425"] - t[f"{v}_be_2425"]) / t["gsdp_2425"]
        t[f"{v}_rev_2324_pp"] = 100 * (t[f"{v}_a_2324"] - t[f"{v}_re_2324"]) / t["gsdp_2324"]
        t[f"{v}_rev_2425_pct"] = 100 * (t[f"{v}_re_2425"] / t[f"{v}_be_2425"] - 1)
        t[f"{v}_rev_2324_pct"] = 100 * (t[f"{v}_a_2324"] / t[f"{v}_re_2324"] - 1)
    return t
