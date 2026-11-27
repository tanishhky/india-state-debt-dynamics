"""Debt-dynamics accounting for each state.

With D the end-of-year debt stock, Y nominal GSDP, PD the primary deficit and IP interest paid,
the stock-flow identity D_t = D_{t-1} + PD_t + IP_t + SFA_t gives, with d = D / Y,

    d_t - d_{t-1} = PD_t / Y_t                      primary deficit
                  + i_t / (1 + g_t) * d_{t-1}         interest, i_t = IP_t / D_{t-1}
                  - gamma_t / (1 + gamma_t) * d_{t-1} real growth erosion
                  - pi_t / (1 + g_t) * d_{t-1}        inflation erosion (GSDP deflator)
                  + SFA_t / Y_t                       stock-flow adjustment (residual)

where 1 + g = (1 + gamma)(1 + pi). Every term is computed from data observed by the end of
fiscal year t; the decomposition is an exact identity, which ``tests/test_identities.py`` checks.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

TERMS = ["primary_deficit", "interest", "real_growth", "inflation", "stock_flow"]


def decompose(panel: pd.DataFrame) -> pd.DataFrame:
    out = []
    for state, g in panel.groupby(level="state"):
        g = g.droplevel("state").sort_index()
        D, Y, RY = g["debt"], g["gsdp"], g["rgsdp"]
        D0, Y0, RY0 = D.shift(1), Y.shift(1), RY.shift(1)
        d0 = D0 / Y0
        gn = Y / Y0 - 1
        gr = RY / RY0 - 1
        pi = (1 + gn) / (1 + gr) - 1
        i = g["ip"] / D0
        sfa = D - D0 - g["gfd"]
        f = pd.DataFrame({
            "d": D / Y, "d_prev": d0, "dd": D / Y - d0,
            "i": i, "g": gn, "gamma": gr, "pi": pi,
            "primary_deficit": g["pd"] / Y,
            "interest": i / (1 + gn) * d0,
            "real_growth": -gr / (1 + gr) * d0,
            "inflation": -pi / (1 + gn) * d0,
            "stock_flow": sfa / Y,
        })
        f["state"] = state
        out.append(f.reset_index())
    res = pd.concat(out, ignore_index=True).set_index(["state", "fy"])
    res["check"] = res[TERMS].sum(axis=1) - res["dd"]
    return res


def cumulate(dec: pd.DataFrame, start_fy: str, end_fy: str) -> pd.DataFrame:
    """Sum each term over fiscal years (start_fy, end_fy], with debt ratios at both ends."""
    rows = []
    for state, g in dec.groupby(level="state"):
        g = g.droplevel("state")
        win = g.loc[(g.index > start_fy) & (g.index <= end_fy)]
        if start_fy not in g.index or end_fy not in g.index or win[TERMS].isna().any().any():
            continue
        r = win[TERMS].sum().to_dict()
        r.update(d_start=g.loc[start_fy, "d"], d_end=g.loc[end_fy, "d"],
                 i_avg=win["i"].mean(), g_avg=win["g"].mean(),
                 gamma_avg=win["gamma"].mean(), pi_avg=win["pi"].mean(),
                 years=len(win), state=state)
        rows.append(r)
    out = pd.DataFrame(rows).set_index("state")
    out["snowball"] = out[["interest", "real_growth", "inflation"]].sum(axis=1)
    out["change"] = out["d_end"] - out["d_start"]
    return out


def stabilising_primary_balance(d: float, i: float, g: float) -> float:
    """Primary deficit (share of GSDP) that holds d constant: pd* = (g - i) / (1 + g) * d."""
    return (g - i) / (1 + g) * d
