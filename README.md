<p align="center">
  <a href="https://www.tanishkyadav.me/projects/india-state-debt"><img src=".github/readme/banner.svg" width="100%" alt="Growth Paid the Interest. Debt of India's 28 states rose from 22.9% to 28.8% of GSDP, FY2015-24, although every state grew faster than its debt cost. Rebuilt from RBI's own spreadsheets."></a>
</p>

<p align="center">
  <a href="https://github.com/tanishhky/india-state-debt-dynamics/actions/workflows/tests.yml"><img src="https://github.com/tanishhky/india-state-debt-dynamics/actions/workflows/tests.yml/badge.svg" alt="tests"></a>
  <img src="https://img.shields.io/static/v1?label=data&message=RBI%2C%20vendored%20%2B%20hashed&color=2A2140&labelColor=0B0A11&style=flat-square" alt="Data: RBI, vendored and hashed">
  <img src="https://img.shields.io/static/v1?label=states&message=28&color=2A2140&labelColor=0B0A11&style=flat-square" alt="28 states">
  <img src="https://img.shields.io/static/v1?label=license&message=MIT&color=2A2140&labelColor=0B0A11&style=flat-square" alt="MIT">
  <a href="https://www.tanishkyadav.me/projects/india-state-debt"><img src="https://img.shields.io/static/v1?label=project%20page&message=tanishkyadav.me&color=BF8A24&labelColor=0B0A11&style=flat-square" alt="Project page"></a>
</p>

<p align="center">
  <b><a href="https://www.tanishkyadav.me/projects/india-state-debt">Project page</a></b> ·
  <a href="#findings">Findings</a> ·
  <a href="#method">Method</a> ·
  <a href="#reproduce">Reproduce</a>
</p>

**Debt dynamics of India's 28 states, FY2015-16 to FY2023-24, rebuilt from the Reserve Bank of India's own spreadsheets.**

Between March 2015 and March 2024 the debt of India's 28 states rose from 22.9% to 28.8% of their combined GSDP.
This repo splits that rise, state by state and year by year, into what caused it: new borrowing, interest, real growth, inflation, and a residual for debt that never passed through the deficit.
It then asks how much growth the states' current deficits need, and how far their own budget numbers move before the audited accounts arrive.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="figures/fig1_aggregate-dark.png">
  <img alt="Debt of India's 28 states as a share of GSDP, and the year-by-year contributions of primary deficits, interest, real growth, inflation and the stock-flow residual" src="figures/fig1_aggregate-light.png">
</picture>

## Findings

<p align="center"><img src=".github/readme/stats.svg" width="100%" alt="Key results: nominal growth beat the effective interest rate in 28 of 28 states; primary deficits added 11.4 points of GSDP; 19 of 28 states need more headroom than the decade delivered; audited 2023-24 deficits came in 1.60 lakh crore rupees below revised estimates."></p>


1. **Growth beat interest in every state.** For the 28 states combined, nominal GSDP grew 10.8% a year while debt cost 7.2%. Real growth (6.2% a year) took 13.8 points of GSDP off the debt ratio and inflation (4.3% a year) took another 9.7, more than the 15.8 points interest added.
2. **Debt rose anyway, because the states kept running primary deficits.** These added 11.4 points and the stock-flow residual 2.4. The ratio rose in 24 of 28 states.
3. **2020-21 was the only year interest outran growth.** Combined nominal GSDP shrank 0.4% and the debt ratio jumped 4.5 points. Nominal growth of 18.8% in 2021-22 took back 1.9 of them.
4. **The cushion is thinner than the decade suggests.** At the primary deficits they actually ran in FY2021-22 to FY2023-24, 19 of 28 states need a wider gap between growth and interest than FY2015-24 delivered just to hold their debt ratio flat. The median requirement is 4.5 points a year; the median delivered was 3.3.
5. **State budgets move twice before they become facts.** In 2024-25, 71% of states revised their fiscal deficit up between the budget and the revised estimate, by ₹1.22 lakh crore across all states. In 2023-24 the audited deficit came in ₹1.60 lakh crore below the revised estimate, and capital spending that did not happen explains 76% of that gap.

## Who borrowed and who grew

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="figures/fig2_states-dark.png">
  <img alt="Cumulative contributions to the change in each state's debt-to-GSDP ratio, FY2015-16 to FY2023-24" src="figures/fig2_states-light.png">
</picture>

Arunachal Pradesh rose most, by 21.6 points, and without its stock-flow residual of 25.1 points its ratio would have fallen.
Its liabilities grew ₹15,696 crore between March 2015 and March 2024: market loans by ₹5,390 crore, loans from the Centre by ₹4,488 crore and reserve funds by ₹3,756 crore (RBI Handbook, Table 176).
Odisha's residual of 8.9 points sits mostly in reserve funds, which grew ₹35,666 crore; RBI counts the state's own reserve balances as liabilities.
Mizoram's ratio fell 14.1 points, driven by real growth, which alone took 26.1 points off.

## Growth against the cost of debt

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="figures/fig3_r_vs_g-dark.png">
  <img alt="Average effective interest rate against average nominal GSDP growth for each state, with the 45-degree line" src="figures/fig3_r_vs_g-light.png">
</picture>

Every state sits above the line where growth equals interest.
Punjab, Himachal Pradesh and Uttarakhand sit closest to it, at about one point a year.
The effective interest rate is interest paid divided by the previous year's debt, so it averages old and new borrowing across every instrument.

## How much headroom is left

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="figures/fig4_gap-dark.png">
  <img alt="Growth minus interest needed to hold each state's debt ratio flat at its recent primary deficit, against what FY2015-24 delivered" src="figures/fig4_gap-light.png">
</picture>

A state with debt ratio $d$ and primary deficit $pd$ (both shares of GSDP) holds $d$ constant only if growth beats interest by $(g-i) = pd\,(1+g)/d$.
The red dots use the audited average primary deficit for FY2021-22 to FY2023-24; the blue dots are what each state actually got.
The result does not hinge on that choice: the 2023-24 deficit alone gives 22 states short, and the 2025-26 budget estimates give 21.

## Budgets against outcomes

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="figures/fig5_revisions-dark.png">
  <img alt="Revision to each state's fiscal deficit from budget to revised estimate in 2024-25, and from revised estimate to audited accounts in 2023-24" src="figures/fig5_revisions-light.png">
</picture>

Each state publishes three numbers for the same year: a budget estimate, a revised estimate eleven months later, and audited accounts a year after the year ends.
Deficits tended to grow at the revision and shrink at the audit, so the revised estimate, often read as the best current figure, overstated the 2023-24 outturn for three states in four.
Bihar shows the pattern most sharply: it budgeted ₹29,095 crore for 2024-25 and revised to ₹82,478 crore, while for 2023-24 it revised to ₹76,466 crore and the audit found ₹35,660 crore.

## Borrowing per resident

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="figures/fig6_per_head-dark.png">
  <img alt="Gross fiscal deficit per resident in 2024-25 revised estimates, with the part that financed a revenue deficit" src="figures/fig6_per_head-light.png">
</picture>

Sikkim borrows the most per resident, ₹45,893 in the 2024-25 revised estimates.
Five states used more than half of their 2024-25 borrowing to cover day-to-day spending: Andhra Pradesh, Haryana, Kerala, Punjab and West Bengal.
Small states lead this ranking because their populations are small, so the GSDP-scaled charts above are the fairer comparison.

## Method

<p align="center"><img src=".github/readme/pipeline.svg" width="100%" alt="Pipeline: raw RBI spreadsheets, audited panel, exact decomposition, growth headroom, budget credibility. Estimates meet only the vintage published after them."></p>


With $D$ end-of-year debt, $Y$ nominal GSDP, $PD$ the primary deficit, $IP$ interest paid and $d = D/Y$, the identity $D_t = D_{t-1} + PD_t + IP_t + SFA_t$ gives

$$
d_t - d_{t-1} = \underbrace{\frac{PD_t}{Y_t}}_{\text{primary deficit}} + \underbrace{\frac{i_t}{1+g_t}d_{t-1}}_{\text{interest}} - \underbrace{\frac{\gamma_t}{1+\gamma_t}d_{t-1}}_{\text{real growth}} - \underbrace{\frac{\pi_t}{1+g_t}d_{t-1}}_{\text{inflation}} + \underbrace{\frac{SFA_t}{Y_t}}_{\text{stock-flow}}
$$

where $i_t = IP_t/D_{t-1}$ is the effective interest rate, $g_t$ nominal growth, $\gamma_t$ real growth, $\pi_t$ the GSDP deflator's change, and $(1+g) = (1+\gamma)(1+\pi)$.
The stock-flow term is whatever moved debt without passing through the deficit: borrowing parked in cash or reserve funds, off-budget debt taken onto the books, and reclassifications.
The decomposition is exact by construction, and a test checks that the terms sum to the change in every state-year to machine precision.

**Point in time.** The historical panel holds audited accounts only.
Budget and revised estimates live in a separate frame and are compared only with the vintage published after them.
A test appends fabricated future years with absurd values and confirms that no earlier result changes.

**Coverage.** The 28 states are the unit of analysis.
Delhi, Puducherry and Jammu and Kashmir are left out of the debt analysis: Delhi's debt is about 1% of its GSDP, and Jammu and Kashmir's series breaks at its 2019 reorganisation.
All 31 appear in the per-resident chart.
Andhra Pradesh and Telangana enter from March 2015, after the 2014 bifurcation.
Gujarat has no 2023-24 GSDP in the Handbook, so that one value is backed out of RBI's own debt-to-GSDP ratio and split into real growth and inflation using the other states' deflator; it is flagged in the panel.

## Data

| Source | Released | Used for |
|---|---|---|
| RBI, *State Finances: A Study of Budgets of 2025-26* | 23 Jan 2026 | 2023-24 accounts, 2024-25 revised and 2025-26 budget deficits, interest, capital outlay; debt stock and debt-to-GSDP, March 2008 to March 2026 |
| RBI, *Handbook of Statistics on Indian States 2024-25* | 11 Dec 2025 | Deficits, interest, pensions and capital outlay from 2004-05; GSDP at current and constant prices from 2011-12; liabilities by instrument |
| MoHFW Technical Group on Population Projections (2020) | | State population for 2025 and 2026, checked against the population implied by RBI's own per-capita income tables: within 2% for 29 of 31 |

The raw spreadsheets are in `data/raw/`, unmodified, with their source URLs and SHA-256 hashes in `manifest.json`.
RBI's file server sits behind a browser check, so the files are vendored here rather than downloaded at build time.

## Limits

- Recent GSDP figures are provisional and get revised, so the 2022-23 and 2023-24 growth rates, and every ratio built on them, can move with the next release.
- The stock-flow residual is a single number per state-year. It cannot separate cash build-up from off-budget debt or reclassification, which RBI's liability tables only partly resolve.

## Reproduce

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python scripts/verify_raw.py     # hashes match the manifest
python scripts/build.py          # data/processed/*.csv, results.json, figures/
python -m pytest -q              # identities, parser spot checks, point-in-time tests
```

Every number quoted above is written to `results.json` by the build.

```
src/statefin/
  rbi.py           readers for both RBI publications, one long format with vintages
  panel.py         audited state-year panel, 28-state aggregate, liability composition
  dynamics.py      the decomposition and its cumulation
  credibility.py   budget, revised and audited vintages side by side
  plots.py         figures, light and dark
scripts/build.py   end-to-end build
tests/             identities, spot values, point-in-time checks
```

## Licence

Code: MIT. Data: Reserve Bank of India and Ministry of Health and Family Welfare publications, reproduced with attribution for replication.

<br>

<p align="center"><sub>Tanishk Yadav · MS Financial Engineering, New York University · <a href="https://www.tanishkyadav.me">tanishkyadav.me</a></sub></p>
