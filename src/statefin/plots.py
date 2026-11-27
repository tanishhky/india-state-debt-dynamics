"""Figures, each rendered twice: figures/<name>-light.png and figures/<name>-dark.png.

The five decomposition terms keep one colour each across every chart: warm hues for what adds
to debt (primary deficit, interest), cool hues for what erodes it (real growth, inflation),
violet for the stock-flow residual. Both modes were checked with the dataviz palette validator
(lightness band, chroma floor, adjacent CVD separation, normal-vision floor, contrast).
"""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402

THEMES = {
    "light": dict(surface="#ffffff", text="#1b1f24", text2="#59636e", grid="#e7eaee", axis="#c9ced6",
                  primary_deficit="#c2185b", interest="#c47f00", real_growth="#257de0",
                  inflation="#00936f", stock_flow="#6a4ce2", shade="#f3f5f8"),
    "dark": dict(surface="#0d1117", text="#e6e8eb", text2="#9aa3ad", grid="#1f262e", axis="#3a434d",
                 primary_deficit="#d9467a", interest="#d28e05", real_growth="#338ced",
                 inflation="#00a888", stock_flow="#9887ef", shade="#151b23"),
}
LABELS = {
    "primary_deficit": "Primary deficit",
    "interest": "Interest",
    "stock_flow": "Stock-flow residual",
    "real_growth": "Real growth",
    "inflation": "Inflation",
}
ORDER_UP = ["primary_deficit", "interest", "stock_flow"]
ORDER_DOWN = ["real_growth", "inflation"]
SOURCE = ("Source: RBI, State Finances: A Study of Budgets of 2025-26; RBI, Handbook of Statistics "
          "on Indian States 2024-25. Author's calculations.")
SHORT = {"Jammu and Kashmir": "J&K", "Andhra Pradesh": "Andhra Pradesh", "Arunachal Pradesh": "Arunachal",
         "Himachal Pradesh": "Himachal", "Madhya Pradesh": "Madhya Pradesh", "Uttar Pradesh": "Uttar Pradesh",
         "All States and UTs": "All states and UTs"}


def _style(t: dict):
    plt.rcParams.update({
        "font.family": ["Helvetica Neue", "Helvetica", "Arial", "DejaVu Sans"],
        "font.size": 10.5, "axes.edgecolor": t["axis"], "axes.labelcolor": t["text2"],
        "axes.facecolor": t["surface"], "figure.facecolor": t["surface"], "savefig.facecolor": t["surface"],
        "xtick.color": t["text2"], "ytick.color": t["text2"], "text.color": t["text"],
        "axes.grid": False, "axes.spines.top": False, "axes.spines.right": False,
        "xtick.major.size": 0, "ytick.major.size": 0, "legend.frameon": False,
        "axes.titlelocation": "left",
    })


def _head(fig, t, title, subtitle, top=0.955):
    fig.text(0.03, top, title, fontsize=17, fontweight="bold", color=t["text"], va="top")
    fig.text(0.03, top - 0.052, subtitle, fontsize=11, color=t["text2"], va="top")


def _foot(fig, t, extra=""):
    fig.text(0.03, 0.014, SOURCE, fontsize=8, color=t["text2"], va="bottom")
    if extra:
        fig.text(0.03, 0.034, extra, fontsize=8, color=t["text2"], va="bottom")


def _grid(ax, t, axis="y"):
    ax.grid(True, axis=axis, color=t["grid"], linewidth=0.8, zorder=0)
    ax.set_axisbelow(True)


def _save(fig, outdir: Path, name: str, mode: str):
    outdir.mkdir(parents=True, exist_ok=True)
    fig.savefig(outdir / f"{name}-{mode}.png", dpi=200)
    plt.close(fig)


def _stack(ax, t, y, values: dict[str, np.ndarray], horizontal: bool, width: float):
    """Stack positive parts upward/rightward and negative parts the other way, 2px surface gaps."""
    pos = np.zeros(len(y))
    neg = np.zeros(len(y))
    for k in ORDER_UP + ORDER_DOWN:
        v = np.nan_to_num(values[k])
        up, dn = np.where(v > 0, v, 0), np.where(v < 0, v, 0)
        for part, base in ((up, pos), (dn, neg)):
            if not np.any(part):
                continue
            kw = dict(color=t[k], edgecolor=t["surface"], linewidth=1.1, zorder=3)
            if horizontal:
                ax.barh(y, part, left=base, height=width, **kw)
            else:
                ax.bar(y, part, bottom=base, width=width, **kw)
        pos += up
        neg += dn


def _term_legend(ax, t, loc="upper left", ncol=5, anchor=None):
    handles = [Patch(facecolor=t[k], edgecolor="none", label=LABELS[k]) for k in ORDER_UP + ORDER_DOWN]
    handles.append(Line2D([], [], marker="D", color="none", markerfacecolor=t["text"], markeredgecolor=t["surface"],
                          markersize=7, label="Net change"))
    kw = dict(loc=loc, ncol=ncol, fontsize=9.5, handlelength=1.1, columnspacing=1.4, labelcolor=t["text"])
    if anchor is not None:
        kw["bbox_to_anchor"] = anchor
    ax.legend(handles=handles, **kw)


# --------------------------------------------------------------------------------------------
def fig_aggregate(t, mode, out, dec, proj, agg_name):
    a = dec.loc[agg_name].dropna(subset=["dd"])
    a = a.loc["2012-13":"2023-24"]
    fig = plt.figure(figsize=(11, 7.6))
    gs = fig.add_gridspec(2, 1, height_ratios=[1, 1.55], hspace=0.36, left=0.08, right=0.97, top=0.82, bottom=0.08)
    ax1, ax2 = fig.add_subplot(gs[0]), fig.add_subplot(gs[1])

    lvl = dec.loc[agg_name]["d"].loc["2011-12":"2023-24"].dropna() * 100
    x = np.arange(len(lvl))
    ax1.plot(x, lvl.values, color=t["text"], linewidth=2, zorder=3, solid_capstyle="round")
    ax1.scatter(x[-1], lvl.values[-1], s=40, color=t["text"], zorder=4, edgecolor=t["surface"], linewidth=1.5)
    px = [len(lvl), len(lvl) + 1]
    py = [proj["Mar-2025"] * 100, proj["Mar-2026"] * 100]
    ax1.plot([x[-1]] + px, [lvl.values[-1]] + py, color=t["text2"], linewidth=1.6, linestyle=(0, (3, 2)), zorder=2)
    ax1.scatter(px, py, s=40, facecolor=t["surface"], edgecolor=t["text2"], linewidth=1.6, zorder=4)
    ax1.annotate(f"{lvl.values[-1]:.1f}%", (x[-1], lvl.values[-1]), xytext=(-8, 10), textcoords="offset points",
                 ha="right", fontsize=10, color=t["text"], fontweight="bold")
    ax1.annotate(f"{py[1]:.1f}% budgeted", (px[1], py[1]), xytext=(0, 10), textcoords="offset points",
                 ha="center", fontsize=9.5, color=t["text2"])
    ax1.annotate(f"{lvl.values[0]:.1f}%", (x[0], lvl.values[0]), xytext=(0, 10), textcoords="offset points",
                 ha="center", fontsize=10, color=t["text"])
    labels = [fy for fy in lvl.index] + ["2024-25\nrevised", "2025-26\nbudget"]
    ax1.set_xticks(list(x) + px, [lab if "\n" in lab else lab[:4] + "-" + lab[-2:] for lab in labels], fontsize=8.5)
    ax1.set_xlim(-0.6, px[-1] + 0.6)
    ax1.set_ylim(min(lvl.min(), min(py)) - 3, max(lvl.max(), max(py)) + 4)
    ax1.set_ylabel("Debt, % of GSDP (end-March)")
    _grid(ax1, t)
    ax1.set_title("Outstanding liabilities of the 28 states, as a share of their combined GSDP",
                  fontsize=10.5, color=t["text2"], pad=6)

    vals = {k: a[k].values * 100 for k in ORDER_UP + ORDER_DOWN}
    xb = np.arange(len(a))
    _stack(ax2, t, xb, vals, horizontal=False, width=0.62)
    ax2.scatter(xb, a["dd"].values * 100, marker="D", s=46, color=t["text"], edgecolor=t["surface"], linewidth=1.3, zorder=5)
    ax2.axhline(0, color=t["axis"], linewidth=1, zorder=2)
    ax2.set_xticks(xb, [fy[:4] + "-" + fy[-2:] for fy in a.index], fontsize=8.5)
    ax2.set_ylabel("Contribution to the change, pp of GSDP")
    _grid(ax2, t)
    covid = list(a.index).index("2020-21")
    ax2.annotate("2020-21: output shrank, the only year\ninterest outran growth",
                 (covid - 0.33, a.loc["2020-21", "dd"] * 100), xytext=(-20, 6), textcoords="offset points",
                 fontsize=9, color=t["text"], ha="right", va="center",
                 arrowprops=dict(arrowstyle="-", color=t["text2"], linewidth=0.8))
    _term_legend(ax2, t, loc="lower left", ncol=6, anchor=(-0.01, 0.985))
    _head(fig, t, "Growth paid the interest. Deficits still raised the debt.",
          "India's 28 states, FY2012-13 to FY2023-24 (audited accounts), then the 2024-25 revised estimate "
          "and 2025-26 budget.")
    _foot(fig, t)
    _save(fig, out, "fig1_aggregate", mode)


def fig_states(t, mode, out, cum, states):
    c = cum.loc[[s for s in states if s in cum.index]].sort_values("change")
    fig, ax = plt.subplots(figsize=(11, 10.5))
    fig.subplots_adjust(left=0.17, right=0.93, top=0.84, bottom=0.105)
    y = np.arange(len(c))
    _stack(ax, t, y, {k: c[k].values * 100 for k in ORDER_UP + ORDER_DOWN}, horizontal=True, width=0.64)
    ax.scatter(c["change"].values * 100, y, marker="D", s=44, color=t["text"], edgecolor=t["surface"],
               linewidth=1.3, zorder=5)
    hi = (c[["primary_deficit", "interest"]].clip(lower=0).sum(axis=1) + c["stock_flow"].clip(lower=0)) * 100
    for yi, (s, row) in zip(y, c.iterrows()):
        ax.text(hi.loc[s] + 1.2, yi, f"{row['change'] * 100:+.1f}", va="center", fontsize=9,
                color=t["text"], fontweight="bold")
    ax.axvline(0, color=t["axis"], linewidth=1, zorder=2)
    ax.set_yticks(y, [SHORT.get(s, s) for s in c.index], fontsize=9.5)
    ax.tick_params(axis="y", colors=t["text"])
    ax.set_xlabel("Cumulative contribution to the change in debt-to-GSDP, pp, FY2015-16 to FY2023-24")
    _grid(ax, t, axis="x")
    ax.set_ylim(-0.8, len(c) - 0.2)
    _term_legend(ax, t, loc="lower left", ncol=6, anchor=(-0.02, 1.0))
    n_up = int((c["change"] > 0).sum())
    _head(fig, t, f"Debt rose in {n_up} of {len(c)} states, though growth beat interest in all of them",
          "What moved each state's debt-to-GSDP ratio over nine years. Number on the right: net change, "
          "percentage points.", top=0.965)
    _foot(fig, t, "Gujarat FY2023-24 GSDP backed out of RBI's debt-to-GSDP ratio.")
    _save(fig, out, "fig2_states", mode)


def fig_r_vs_g(t, mode, out, cum, states):
    c = cum.loc[[s for s in states if s in cum.index]]
    xi, yg = c["i_avg"] * 100, c["g_avg"] * 100
    fig, ax = plt.subplots(figsize=(10, 7.4))
    fig.subplots_adjust(left=0.09, right=0.96, top=0.84, bottom=0.11)
    lo, hi = 4.0, 15.0
    ax.fill_between([lo, hi], [lo, hi], [hi, hi], color=t["shade"], zorder=0, linewidth=0)
    ax.plot([lo, hi], [lo, hi], color=t["text2"], linewidth=1.2, zorder=1)
    ax.text(4.4, 14.3, "Above the line, the debt ratio shrinks on its own\nunless new borrowing outpaces it",
            color=t["text2"], fontsize=9.5, va="top")
    ax.scatter(xi, yg, s=58, color=t["real_growth"], edgecolor=t["surface"], linewidth=1.6, zorder=3)
    gap = yg - xi
    pick = {"Sikkim", "Telangana", "Mizoram", "Odisha", "Karnataka", "Punjab", "Himachal Pradesh",
            "Uttarakhand", "Tamil Nadu", "Kerala", "Uttar Pradesh"}
    offs = {"Punjab": (8, -4), "Kerala": (-8, -10), "Himachal Pradesh": (8, -6), "Uttarakhand": (-8, -4),
            "Telangana": (-8, 6), "Tamil Nadu": (8, 2), "Mizoram": (6, 6), "Uttar Pradesh": (8, 5),
            "Odisha": (8, 3), "Karnataka": (8, 3), "Sikkim": (8, 3)}
    for s in pick:
        dx, dy = offs.get(s, (7, 3))
        ax.annotate(SHORT.get(s, s), (xi[s], yg[s]), xytext=(dx, dy), textcoords="offset points",
                    fontsize=9, color=t["text"], ha="left" if dx > 0 else "right")
    ax.set_xlim(lo, 10.5)
    ax.set_ylim(lo + 3, hi)
    q0, q1 = ax.transData.transform((9.0, 9.0)), ax.transData.transform((10.0, 10.0))
    ang = np.degrees(np.arctan2(q1[1] - q0[1], q1[0] - q0[0]))
    ax.text(9.55, 9.75, "growth = interest", rotation=ang, rotation_mode="anchor", color=t["text2"],
            fontsize=9, ha="center", va="bottom")
    ax.set_xlabel("Effective interest rate on debt, % a year (interest paid / opening debt)")
    ax.set_ylabel("Nominal GSDP growth, % a year")
    _grid(ax, t, axis="both")
    _head(fig, t, f"All {len(c)} states grew faster than their debt cost them",
          "Averages over FY2015-16 to FY2023-24. Median gap: "
          f"{gap.median():.1f} percentage points a year.", top=0.965)
    _foot(fig, t)
    _save(fig, out, "fig3_r_vs_g", mode)


def fig_gap(t, mode, out, need):
    n = need.dropna(subset=["gap_required", "gap_delivered"]).sort_values("gap_required")
    fig, ax = plt.subplots(figsize=(11, 10))
    fig.subplots_adjust(left=0.17, right=0.95, top=0.80, bottom=0.10)
    y = np.arange(len(n))
    req, dlv = n["gap_required"] * 100, n["gap_delivered"] * 100
    short = req > dlv
    for yi, r, d, s in zip(y, req, dlv, short):
        ax.plot([d, r], [yi, yi], color=t["primary_deficit"] if s else t["axis"], linewidth=2,
                alpha=0.55 if s else 1, zorder=2, solid_capstyle="round")
    ax.scatter(dlv, y, s=56, color=t["real_growth"], edgecolor=t["surface"], linewidth=1.5, zorder=3,
               label="Delivered: average growth minus interest, FY2015-16 to FY2023-24")
    ax.scatter(req, y, s=56, color=t["primary_deficit"], edgecolor=t["surface"], linewidth=1.5, zorder=4,
               label="Needed to hold debt-to-GSDP flat at recent primary deficits")
    ax.axvline(0, color=t["axis"], linewidth=1, zorder=1)
    ax.set_yticks(y, [SHORT.get(s, s) for s in n.index], fontsize=9.5)
    ax.tick_params(axis="y", colors=t["text"])
    ax.set_xlabel("Growth minus interest rate, percentage points a year")
    _grid(ax, t, axis="x")
    ax.set_ylim(-0.8, len(n) - 0.2)
    ax.legend(loc="lower left", bbox_to_anchor=(-0.02, 1.0), ncol=1, fontsize=9.5, labelcolor=t["text"],
              handletextpad=0.4)
    k = int(short.sum())
    _head(fig, t, f"{k} of {len(n)} states run deficits that need more growth than the last decade gave",
          "Primary deficits are the audited FY2021-22 to FY2023-24 average; debt is end-March 2024. "
          "A red line marks a shortfall.", top=0.965)
    _foot(fig, t, "Needed gap = primary deficit x (1 + g) / debt ratio, with g the state's FY2015-24 average "
                  "nominal growth. A negative value means a primary surplus.")
    _save(fig, out, "fig4_gap", mode)


def fig_revisions(t, mode, out, rev, states):
    r = rev.loc[[s for s in states if s in rev.index]].copy().sort_values("gfd_rev_2425_pp")
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 10), sharey=True)
    fig.subplots_adjust(left=0.15, right=0.97, top=0.84, bottom=0.10, wspace=0.08)
    y = np.arange(len(r))
    for ax, col, ttl in [(axes[0], "gfd_rev_2425_pp", "2024-25: budget to revised estimate"),
                         (axes[1], "gfd_rev_2324_pp", "2023-24: revised estimate to audited accounts")]:
        v = r[col].values
        ax.barh(y, v, height=0.62, color=[t["primary_deficit"] if x > 0 else t["real_growth"] for x in v],
                edgecolor=t["surface"], linewidth=1.0, zorder=3)
        ax.axvline(0, color=t["axis"], linewidth=1, zorder=2)
        ax.set_title(ttl, fontsize=11, color=t["text"], fontweight="bold", pad=8)
        _grid(ax, t, axis="x")
        ax.set_xlabel("Revision to the fiscal deficit, pp of GSDP")
        lim = np.nanmax(np.abs(r[["gfd_rev_2425_pp", "gfd_rev_2324_pp"]].values)) * 1.08
        ax.set_xlim(-lim, lim)
    axes[0].set_yticks(y, [SHORT.get(s, s) for s in r.index], fontsize=9.5)
    axes[0].tick_params(axis="y", colors=t["text"])
    axes[0].set_ylim(-0.8, len(r) - 0.2)
    handles = [Patch(color=t["primary_deficit"], label="Deficit revised up"),
               Patch(color=t["real_growth"], label="Deficit revised down")]
    axes[0].legend(handles=handles, loc="lower left", fontsize=9.5, labelcolor=t["text"])
    _head(fig, t, "Deficits are revised up during the year, then underspending pulls them back",
          "Change in each state's gross fiscal deficit between two published vintages, percentage points of GSDP.",
          top=0.965)
    _foot(fig, t, "No year in these data carries all three vintages, so the two steps are shown side by side, "
                  "not chained.")
    _save(fig, out, "fig5_revisions", mode)


def fig_per_head(t, mode, out, ph):
    d = ph.dropna(subset=["gfd_pc_re_2425"]).sort_values("gfd_pc_re_2425")
    fig, ax = plt.subplots(figsize=(11, 10.5))
    fig.subplots_adjust(left=0.17, right=0.93, top=0.86, bottom=0.10)
    y = np.arange(len(d))
    g = d["gfd_pc_re_2425"].values
    rd = np.clip(d["rd_pc_re_2425"].values, 0, None)
    rd = np.minimum(rd, np.clip(g, 0, None))
    ax.barh(y, g, height=0.64, color=t["real_growth"], edgecolor=t["surface"], linewidth=1.0, zorder=3,
            label="Borrowing not used for day-to-day spending")
    ax.barh(y, rd, height=0.64, color=t["primary_deficit"], edgecolor=t["surface"], linewidth=1.0, zorder=4,
            label="Borrowing that paid for day-to-day spending (revenue deficit)")
    for yi, v in zip(y, g):
        ax.text(v + 400, yi, f"{v:,.0f}", va="center", fontsize=8.8, color=t["text"])
    ax.set_yticks(y, [SHORT.get(s, s) for s in d.index], fontsize=9.5)
    ax.tick_params(axis="y", colors=t["text"])
    ax.set_xlabel("Gross fiscal deficit per resident, rupees, 2024-25 revised estimates")
    ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:,.0f}"))
    _grid(ax, t, axis="x")
    ax.set_ylim(-0.8, len(d) - 0.2)
    ax.set_xlim(0, g.max() * 1.12)
    ax.legend(loc="lower right", fontsize=9.5, labelcolor=t["text"])
    _head(fig, t, "Borrowing per resident, and how much of it covered running costs",
          "All 28 states and 3 legislature UTs. Population: MoHFW Technical Group projections for 2025.",
          top=0.965)
    _foot(fig, t)
    _save(fig, out, "fig6_per_head", mode)


def render_all(root: Path, full, dec, cum, need, rev, ph, states, window, proj, agg_name):
    out = root / "figures"
    for mode, t in THEMES.items():
        _style(t)
        fig_aggregate(t, mode, out, dec, proj, agg_name)
        fig_states(t, mode, out, cum, states)
        fig_r_vs_g(t, mode, out, cum, states)
        fig_gap(t, mode, out, need)
        fig_revisions(t, mode, out, rev, states)
        fig_per_head(t, mode, out, ph)
