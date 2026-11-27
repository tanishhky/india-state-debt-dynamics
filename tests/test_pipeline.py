"""Checks that the numbers are right by construction.

Run: python -m pytest -q
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from statefin import credibility, dynamics, panel, rbi  # noqa: E402

STATES_28 = [s for s in rbi.STATES_31 if s not in rbi.UTS]


@pytest.fixture(scope="module")
def src():
    return panel.load_sources()


@pytest.fixture(scope="module")
def p(src):
    return panel.accounts_panel(src)


# ---- the parser reads the cells RBI printed ------------------------------------------------------
def test_parser_spot_values(src):
    gfd = src["sf_gfd"]
    cell = gfd[(gfd.state == "Andhra Pradesh") & (gfd.period == "2023-24") & (gfd.item == "Receipts")]
    assert cell.value.item() == pytest.approx(173767.0)
    debt = src["sf_debt"]
    assert debt[(debt.state == "Goa") & (debt.period == "Mar-2008")].value.item() == pytest.approx(6642.2)
    assert set(debt[debt.period == "Mar-2026"].vintage) == {"BE"}
    assert set(debt[debt.period == "Mar-2025"].vintage) == {"RE"}


def test_all_31_states_present(src):
    for key in ["sf_gfd", "sf_debt", "hb_gfd", "hb_ip"]:
        assert set(rbi.STATES_31) <= set(src[key].state), key


# ---- accounting identities ----------------------------------------------------------------------
def test_gfd_decomposition_identity(src):
    """Statement 4: GFD = revenue deficit + capital outlay + net lending - non-debt capital receipts."""
    d = src["sf_decomp"]
    w = d.pivot_table(index=["state", "period"], columns="item", values="value").fillna(0)
    rhs = w["Revenue Deficit"] + w["Capital Outlay"] + w["Net Lending"] - w["Non–debt Capital Receipts"]
    assert np.allclose(w["GFD"], rhs, atol=1.0)


def test_primary_deficit_matches_rbi(p):
    x = p.dropna(subset=["pd", "pd_rbi"])
    assert len(x) > 500
    assert (x["pd"] - x["pd_rbi"]).abs().max() <= 1.0     # rounding to the nearest crore


def test_debt_ratio_matches_rbi(p):
    x = p.dropna(subset=["debt", "gsdp", "debt_gsdp_rbi"])
    x = x[x.index.get_level_values("fy") >= "2011-12"]
    gap = (100 * x["debt"] / x["gsdp"] - x["debt_gsdp_rbi"]).abs()
    assert gap.median() < 0.1
    assert gap.quantile(0.95) < 1.0


def test_decomposition_is_exact(p):
    dec = dynamics.decompose(p)
    assert dec["check"].abs().max() < 1e-12


def test_cumulative_terms_sum_to_change(p):
    cum = dynamics.cumulate(dynamics.decompose(p), "2014-15", "2023-24")
    total = cum[dynamics.TERMS].sum(axis=1)
    # cumulating the identity term by term reproduces the change in the debt ratio exactly
    assert np.allclose(total, cum["change"], atol=1e-12)


# ---- point in time: past results never depend on later data --------------------------------------
def test_future_injection_leaves_history_unchanged(p):
    """Append fabricated future years with absurd values; every earlier row must be identical."""
    base = dynamics.decompose(p)
    fake = []
    for st in rbi.STATES_31:
        for k, fy in enumerate(["2030-31", "2031-32"]):
            fake.append(dict(state=st, fy=fy, gsdp=1e9 * (k + 1), rgsdp=1e8, gfd=1e7, rd=0, ip=1e6, co=0,
                             pension=0, pd_rbi=np.nan, debt=5e9, debt_gsdp_rbi=np.nan, pd=9e6,
                             gsdp_imputed=False, rgsdp_imputed=False))
    poisoned = pd.concat([p, pd.DataFrame(fake).set_index(["state", "fy"])]).sort_index()
    after = dynamics.decompose(poisoned)
    common = base.index
    pd.testing.assert_frame_equal(base.loc[common], after.loc[common])


def test_panel_holds_accounts_only(src):
    """Budget and revised estimates must never leak into the historical panel."""
    p = panel.accounts_panel(src)
    gfd_hb = src["hb_gfd"]
    be_re = gfd_hb[gfd_hb.vintage.isin(["BE", "RE"])]
    for _, row in be_re.iterrows():
        if (row.state, row.period) in p.index:
            # the only accounts value allowed for that year is the audited one from State Finances
            sf = src["sf_gfd"]
            acc = sf[(sf.state == row.state) & (sf.period == row.period) & (sf.vintage == "A")
                     & (sf.item == "Surplus(–)/ Deficit(+)")]
            val = p.loc[(row.state, row.period), "gfd"]
            if len(acc) == 0:
                assert pd.isna(val), (row.state, row.period)   # no audited figure yet: stays empty
            else:
                assert val == pytest.approx(acc.value.item())


def test_revision_vintages_are_ordered(src):
    rev = credibility.revisions(src)
    # 2024-25 BE comes from the earlier publication, RE from the later one; both present for every state
    assert rev.loc[STATES_28, ["gfd_be_2425", "gfd_re_2425", "gfd_re_2324", "gfd_a_2324"]].notna().all().all()


# ---- the imputed cells are few and flagged -------------------------------------------------------
def test_imputation_is_flagged_and_rare(p):
    window = p[(p.index.get_level_values("fy") >= "2014-15") & (p.index.get_level_values("fy") <= "2023-24")]
    flagged = window[window["gsdp_imputed"] | window["rgsdp_imputed"]]
    assert list(flagged.index) == [("Gujarat", "2023-24")]
