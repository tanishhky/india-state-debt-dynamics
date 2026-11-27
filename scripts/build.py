"""End-to-end build: RBI spreadsheets -> tidy CSVs -> results.json -> figures.

    python scripts/build.py            # everything
    python scripts/build.py --no-figs  # numbers only
"""
from __future__ import annotations

import argparse
import json
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
warnings.filterwarnings("ignore", category=UserWarning)

from statefin import credibility, dynamics, panel, rbi  # noqa: E402

OUT = ROOT / "data" / "processed"
STATES_28 = [s for s in rbi.STATES_31 if s not in rbi.UTS]
WINDOW = ("2014-15", "2023-24")   # closing debt Mar-2015 -> Mar-2024, nine fiscal years


def r(x, n=1):
    return None if x is None or (isinstance(x, float) and np.isnan(x)) else round(float(x), n)


def main(figs: bool = True) -> dict:
    OUT.mkdir(parents=True, exist_ok=True)
    src = panel.load_sources()
    p = panel.accounts_panel(src)
    agg = panel.aggregate(p, STATES_28)
    full = pd.concat([p, agg]).sort_index()
    full.to_csv(OUT / "panel_accounts.csv")

    dec = dynamics.decompose(full)
    dec.to_csv(OUT / "debt_decomposition_annual.csv")
    cum = dynamics.cumulate(dec, *WINDOW)
    cum.to_csv(OUT / "debt_decomposition_2015_2024.csv")

    res: dict = {"window": "FY2015-16 to FY2023-24 (debt end-March 2015 to end-March 2024)"}

    # ---- 1. the 28-state aggregate -------------------------------------------------------
    a = cum.loc[panel.AGG_28]
    res["aggregate"] = {k: r(100 * a[k]) for k in
                        ["d_start", "d_end", "change", "primary_deficit", "interest", "real_growth",
                         "inflation", "stock_flow", "snowball", "i_avg", "g_avg", "gamma_avg", "pi_avg"]}
    ad = dec.loc[panel.AGG_28]
    res["aggregate_annual"] = {fy: {k: r(100 * ad.loc[fy, k], 2) for k in
                                    ["d", "dd", "i", "g", "primary_deficit", "interest", "real_growth",
                                     "inflation", "stock_flow"]} for fy in ad.index if pd.notna(ad.loc[fy, "dd"])}
    yrs_i_above_g = [fy for fy in ad.index if pd.notna(ad.loc[fy, "i"]) and ad.loc[fy, "i"] > ad.loc[fy, "g"]]
    res["aggregate_years_i_above_g"] = yrs_i_above_g

    # ---- 2. cross-state ----------------------------------------------------------------------
    c = cum.loc[[s for s in STATES_28 if s in cum.index]]
    res["n_states"] = int(len(c))
    res["states_g_above_i"] = int((c["g_avg"] > c["i_avg"]).sum())
    res["states_debt_up"] = int((c["change"] > 0).sum())
    res["states_snowball_negative"] = int((c["snowball"] < 0).sum())
    res["median"] = {k: r(100 * c[k].median()) for k in
                     ["change", "primary_deficit", "interest", "real_growth", "inflation", "stock_flow",
                      "snowball", "i_avg", "g_avg"]}
    res["growth_beats_interest_by_pp_median"] = r(100 * (c["g_avg"] - c["i_avg"]).median())
    res["largest_increase"] = {s: r(100 * c.loc[s, "change"]) for s in c["change"].nlargest(5).index}
    res["largest_decrease"] = {s: r(100 * c.loc[s, "change"]) for s in c["change"].nsmallest(3).index}
    res["largest_stock_flow"] = {s: r(100 * c.loc[s, "stock_flow"]) for s in c["stock_flow"].nlargest(4).index}
    res["gsdp_imputed"] = [f"{s} {fy}" for s, fy in p.index[p["gsdp_imputed"]] if fy <= WINDOW[1]]
    res["rgsdp_imputed"] = [f"{s} {fy}" for s, fy in p.index[p["rgsdp_imputed"]] if fy <= WINDOW[1]]

    # ---- 3. the growth headroom each state's deficits need ------------------------------------
    # Holding d constant needs (g - i) = pd * (1 + g) / d. Primary deficit pd is the audited
    # average of the last three accounts years (FY2021-22 to FY2023-24); d is end-March 2024;
    # g is the state's own FY2015-24 average. Robustness: last audited year alone, and the
    # 2025-26 budget estimate.
    pdr = (p["pd"] / p["gsdp"]).unstack("fy")
    d24 = (p["debt"] / p["gsdp"]).xs("2023-24", level="fy")
    need = pd.DataFrame({
        "pd_3y": pdr[["2021-22", "2022-23", "2023-24"]].mean(axis=1),
        "pd_2324": pdr["2023-24"],
        "d_2024": d24,
    }).loc[[s for s in STATES_28 if s in c.index]]
    pk = credibility._pick
    gfd_be = pk(src["sf_gfd"], "Surplus(–)/ Deficit(+)", "2025-26", "BE")
    ip_be = pk(src["sf_ip"], "Gross", "2025-26", "BE")
    need["pd_be_2526"] = ((gfd_be - ip_be) / credibility.rbi_gsdp(src, "Mar-2026", "BE")).reindex(need.index)
    need["d_2025_re"] = (pk(src["sf_debt_gsdp"], "value", "Mar-2025", "RE") / 100).reindex(need.index)
    g_ref = c["g_avg"].reindex(need.index)
    need["gap_delivered"] = (c["g_avg"] - c["i_avg"]).reindex(need.index)
    need["gap_required"] = need["pd_3y"] * (1 + g_ref) / need["d_2024"]
    need["gap_required_2324"] = need["pd_2324"] * (1 + g_ref) / need["d_2024"]
    need["gap_required_be"] = need["pd_be_2526"] * (1 + g_ref) / need["d_2025_re"]
    need.to_csv(OUT / "growth_headroom.csv")
    short = lambda col: sorted(need.index[need[col] > need["gap_delivered"]].tolist())
    res["gap"] = {
        "states_needing_more": short("gap_required"),
        "n_needing_more": len(short("gap_required")),
        "n_needing_more_2324_only": len(short("gap_required_2324")),
        "n_needing_more_budget_2526": len(short("gap_required_be")),
        "median_required_pp": r(100 * need["gap_required"].median()),
        "median_delivered_pp": r(100 * need["gap_delivered"].median()),
        "n_primary_deficit_3y": int((need["pd_3y"] > 0).sum()),
    }

    # ---- 4. budget revisions ------------------------------------------------------------------
    rev = credibility.revisions(src)
    rev.to_csv(OUT / "budget_revisions.csv")
    rs = rev.loc[[s for s in STATES_28 if s in rev.index]]
    allr = rev.loc["All States and UTs"]
    res["revisions"] = {
        "gfd_2425_be_to_re_median_pct": r(rs["gfd_rev_2425_pct"].median()),
        "gfd_2425_share_revised_up": r(100 * (rs["gfd_rev_2425_pct"] > 0).mean(), 0),
        "gfd_2425_all_states_pct": r(allr["gfd_rev_2425_pct"]),
        "gfd_2425_all_states_crore": r(allr["gfd_re_2425"] - allr["gfd_be_2425"], 0),
        "gfd_2324_re_to_a_median_pct": r(rs["gfd_rev_2324_pct"].median()),
        "gfd_2324_share_above_re": r(100 * (rs["gfd_rev_2324_pct"] > 0).mean(), 0),
        "gfd_2324_all_states_pct": r(allr["gfd_rev_2324_pct"]),
        "gfd_2324_all_states_crore": r(allr["gfd_a_2324"] - allr["gfd_re_2324"], 0),
        "co_2324_re_to_a_median_pct": r(rs["co_rev_2324_pct"].median()),
        "co_2324_share_underspent": r(100 * (rs["co_rev_2324_pct"] < 0).mean(), 0),
        "co_2324_all_states_crore": r(allr["co_a_2324"] - allr["co_re_2324"], 0),
        "rd_2324_all_states_crore": r(allr["rd_a_2324"] - allr["rd_re_2324"], 0),
        "co_2425_all_states_pct": r(allr["co_rev_2425_pct"]),
        "bihar": {k: r(rev.loc["Bihar", k], 0) for k in ["gfd_be_2425", "gfd_re_2425", "gfd_re_2324", "gfd_a_2324"]},
    }
    res["revisions"]["co_share_of_2324_shortfall"] = r(
        100 * (allr["co_a_2324"] - allr["co_re_2324"]) / (allr["gfd_a_2324"] - allr["gfd_re_2324"]), 0)

    # ---- 5. the first draft's per-head ranking, rebuilt ----------------------------------------
    pop = pd.read_csv(ROOT / "data" / "population_mohfw.csv").set_index("state")
    ph = pd.DataFrame({
        "gfd_re_2425": rev["gfd_re_2425"], "rd_re_2425": rev["rd_re_2425"],
        "gfd_be_2526": gfd_be, "rd_be_2526": credibility._pick(src["sf_rd"], "Revenue Surplus (–)/ Deficit (+)", "2025-26", "BE"),
    }).loc[rbi.STATES_31]
    ph["gfd_pc_re_2425"] = ph["gfd_re_2425"] * 1e7 / pop["pop_2025"]
    ph["rd_pc_re_2425"] = ph["rd_re_2425"] * 1e7 / pop["pop_2025"]
    ph["gfd_pc_be_2526"] = ph["gfd_be_2526"] * 1e7 / pop["pop_2026"]
    ph["rd_share_of_gfd_re_2425"] = 100 * ph["rd_re_2425"] / ph["gfd_re_2425"]
    ph.to_csv(OUT / "per_head_borrowing.csv")
    res["per_head"] = {
        "top5_re_2425": {s: r(ph.loc[s, "gfd_pc_re_2425"], 0) for s in ph["gfd_pc_re_2425"].nlargest(5).index},
        "bihar_re_2425": r(ph.loc["Bihar", "gfd_pc_re_2425"], 0),
        "bihar_be_2526": r(ph.loc["Bihar", "gfd_pc_be_2526"], 0),
        "states_borrowing_for_revenue_gap_over_half": sorted(
            ph.index[(ph["rd_share_of_gfd_re_2425"] > 50)].tolist()),
    }

    # ---- 6. where the stock-flow residual sits (Handbook Table 176) ---------------------------
    comp = {}
    for st in ["Arunachal Pradesh", "Odisha", "Nagaland"]:
        a0, a1 = panel.liability_composition(st, 2015), panel.liability_composition(st, 2024)
        ch = (a1 - a0).drop(labels=["Total Internal Debt"], errors="ignore")
        comp[st] = {"total_change_crore": r(ch.get("Outstanding Liabilities"), 0),
                    "by_instrument_crore": {k: r(v, 0) for k, v in ch.drop("Outstanding Liabilities").items()
                                            if abs(v) >= 500}}
    res["liability_composition_2015_2024"] = comp

    # ---- 7. projected aggregate debt ratio (revised 2024-25, budget 2025-26) -----------------
    proj = {}
    for m, v in [("Mar-2025", "RE"), ("Mar-2026", "BE"), ("Mar-2024", "A")]:
        debt = credibility._pick(src["sf_debt"], "value", m, v).loc[STATES_28]
        y = credibility.rbi_gsdp(src, m, v).loc[STATES_28]
        proj[m] = float(debt.sum() / y.sum())
    res["aggregate_projection_pct"] = {k: r(100 * v) for k, v in proj.items()}
    res["aggregate_mar2024_two_gsdp_sources_pp"] = r(100 * (dec.loc[(panel.AGG_28, "2023-24"), "d"] - proj["Mar-2024"]), 2)

    (ROOT / "results.json").write_text(json.dumps(res, indent=2, ensure_ascii=False))
    if figs:
        from statefin import plots
        plots.render_all(ROOT, full, dec, cum, need, rev, ph, STATES_28, WINDOW, proj, panel.AGG_28)
    return res


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-figs", action="store_true")
    a = ap.parse_args()
    out = main(figs=not a.no_figs)
    print(json.dumps({k: v for k, v in out.items() if k != "aggregate_annual"}, indent=1, ensure_ascii=False))
