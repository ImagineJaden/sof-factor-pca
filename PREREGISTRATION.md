# Part 2 pre-registration

Written 2026-12-06, ~9:35 pm ET, **before** running any of the tests below.

## Question

Bessembinder, Burt & Hrdlicka (BBH) report out-of-sample Sharpe ratios of 2–4 from PCA/tangency portfolios of
published factors. For a fund trading smaller U.S. stocks: **does that edge survive after 2005, how much of it comes
from microcaps, and is it large enough to pay microcap trading costs?**

## What we had already seen

During Part 1 we looked at one exploratory breakdown: BBH's averaged OOS Sharpe by formation era (pre-1990, 1990–2004,
2005–2016, 2017+) for all-stock CZ and JKP factors. It showed a large decline after 2005. We had **not** looked at
microcap-excluded factors, calendar-time strategy returns, turnover or costs.

## Strategy (fixed)

- BBH baseline method, unchanged: |CAPM alpha t| ≥ 3 → N_t PCs of the IS correlation matrix → IS tangency weights.
- Implemented as a tradable strategy: weights formed with data through month t, held in month t+1, re-formed monthly.
- Weights scaled so total gross factor exposure Σ|w_i| = 1 each month.
- Two in-sample windows, both reported: **120 months and 60 months.** A test passes only if **both** pass.

## Data (fixed)

| Name | Source | Role |
|---|---|---|
| CZ-all | CZ `PredictorLSretWide` (original-paper construction) | primary: includes microcaps |
| CZ-exMicro | CZ `LiqScreen_ME_gt_NYSE20pct` (same construction, stocks below NYSE 20th pct size removed) | primary: microcaps removed |
| CZ-NYSE, CZ-Px5 | CZ `LiqScreen_NYSEonly`, `LiqScreen_Price_gt_5` | robustness |
| JKP capped-VW / EW / VW | JKP USA all factors | robustness |

Microcap contribution = CZ-all minus CZ-exMicro.

## Periods (fixed)

- 1963–2005: the era most of the literature studied
- **2006–2025: "after 2005"** (test period for rule 1)
- **2021–2025: holdout.** BBH's data end in Dec 2020, so they never saw these years.

## Pass/fail rules (chosen by Jaden before results)

1. **Still works:** annualised Sharpe (gross of costs) of the CZ-all strategy over 2006–2025 **> 0.5**, and its
   Sharpe over the 2021–2025 holdout **> 0**.
2. **Survives costs:** break-even one-way trading cost over 2006–2025 **> 1.0%**.
3. Both rules must hold for both the 120- and 60-month windows. Anything else is reported as a fail.

## Cost model (fixed)

Monthly one-way dollar volume per $1 of gross exposure:

  volume_t = Σ_i |w_i,t − w_i,t−1| × 2  +  Σ_i |w_i,t| × 2 × τ

The first term is reallocation across factors (both legs); the second is the factors' own rebalancing, with τ =
one-sided monthly turnover of each leg. Factor-level turnover is not in the public data, so τ is an assumption:
**primary τ = 40%**, with 20% and 60% shown. (Novy-Marx & Velikov 2016: most anomalies with turnover under ~50%/month
survive cost mitigation; few above do.) Netting of trades across overlapping factors is ignored, so costs are
overstated somewhat. Borrow fees and price impact are not modelled, so costs are understated somewhat.

Break-even cost c* = mean gross monthly return / mean monthly volume.

---

# Amendment 1: a legitimate change, and a p-hacking demonstration

Written 2026-12-06, ~9:45 pm ET, **after** seeing the Part 2 verdict (fail) above and **before** running anything
below. Rules 1–2, the cost model, and the periods are unchanged.

## A. Legitimate change (second pre-registered attempt)

**Diagnosis (from the fail):** the BBH tangency portfolio hedges hundreds of factors against each other. That gives a
high Sharpe ratio but tiny return per dollar traded (~16 bp/month per $1 gross) while trading ~150% of gross per
month. Costs, not signal, are the binding constraint. So the change targets return per dollar traded.

**Candidates (fixed now):**

| | Weights | Rebalancing |
|---|---|---|
| V0 | BBH baseline: N_t PCs, tangency | monthly |
| V1 | BBH baseline | weights averaged over the last 12 monthly formations |
| V2 | 1/N: equal weight on every factor with \|CAPM t\| ≥ 3 in-sample, signed by its alpha | monthly |
| V3 | 1/N as in V2 | averaged over the last 12 formations |

All scaled to Σ|w| = 1. V1/V3 cut reallocation; V2/V3 drop the hedge-heavy tangency weights.

**Selection uses 1963–2005 only:** pick the variant with the highest average break-even cost (τ = 40%) across the
120- and 60-month windows, among variants with 1963–2005 Sharpe > 0.5 in both windows. The selected variant is
then tested **once** on 2006–2025 and 2021–2025 with rules 1–2, on CZ-all.

## B. P-hacking demonstration (deliberately bad practice, labelled as such)

Search a grid of choices a researcher could plausibly justify after the fact, **using 2006–2020 data only**:
dataset (CZ-all, CZ-exMicro, CZ-NYSE, CZ-Px5, JKP EW) × IS window (36, 60, 120, 180) × t-cut (2, 3, 4) ×
method (N_t PCs, 5 PCs, 1/N) × smoothing (1, 6, 12, 24 months) × turnover assumption τ (5%, 10%, 20%, 40%) ×
evaluation start (2006, 2009, 2012). "Pass" = Sharpe > 0.5 and break-even > 1% over start–2020. Report how many
specifications were tried and passed, pick the best-looking pass, and then reveal its 2021–2025 holdout result,
which the search never saw.
