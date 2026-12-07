# Factor PCA out-of-sample replication

Replication of Bessembinder, Burt & Hrdlicka (2022), *Factor Returns and Out-of-Sample
Alphas: Factor Construction Matters* (SSRN 4281769), Tables 1–6 and Figures 4–5.

## What the code does

For every month *t*, using only data up to *t*:

1. Take the *h* months ending at *t* (h = 36, 60 or 120) and every factor with complete returns in that window.
2. Regress each factor on Mkt-RF. N_t = number of factors with |alpha t-stat| ≥ 3.
3. Run PCA on the factors' correlation matrix (standardised covariance).
4. Keep the first N_t PCs and form the in-sample max-Sharpe (tangency) portfolio of those PCs.
5. Hold that portfolio over the next *k* months (k = 36, 60 or 120) and record its annualised Sharpe ratio.

The tables report the average of these out-of-sample Sharpe ratios across all *t*.

## Data (not included; all free)

Put the files in `data/raw/` with their original names (subfolders are fine):

| Source | File | Where |
|---|---|---|
| JKP | `[usa]_[all_factors]_[monthly]_[vw_cap].csv` (+ `[ew]`, `[vw]`) | jkpfactors.com → Factor Returns → United States, All 153 Factors, Monthly |
| Chen–Zimmermann | `PredictorLSretWide.csv`, `SignalDoc.csv` | openassetpricing.com → Data → Portfolios / Full Sets OP |
| Chen–Zimmermann (Table 3, Part 2) | `PredictorAltPorts_DecilesEW`, `_DecilesVW`, `_LiqScreen_ME_gt_NYSE20pct`, `_LiqScreen_NYSEonly`, `_LiqScreen_Price_gt_5` (.parquet) | Hugging Face: Portfolios / Full Sets Alt |
| Ken French | `F-F_Research_Data_Factors_CSV.zip` | Data Library → Fama/French 3 Factors |

Zipped JKP/French files can be dropped in as-is or unzipped.

## Requirements

Any laptop with Python 3.10+ (tested on 3.13). No GPU or special hardware. Peak memory is about 0.5 GB; the raw data are about 130 MB. Full run times on a 2-core machine: Part 1 ≈ 2.5 min, Part 2 ≈ 30 s, Part 2b ≈ 2–3 min.

## How to run

```bash
pip install -r requirements.txt
python tests/test_engine.py            # sanity checks on the math (≈10 s)
python src/run_replication.py          # all tables and figures, sample ends 2020-12 (≈1–2 min)
python src/run_replication.py --end 2025-12   # same analysis on the extended sample
python src/part2_microcap.py           # Part 2: post-2005, microcaps, trading costs (≈30 s)
python src/part2b_change_and_phack.py  # Part 2b: pre-registered change + p-hacking demo (≈2–3 min, 2 cores)
python src/part2c_net_sharpe.py        # exploratory: net-of-cost Sharpe, baseline vs change (≈30 s)
```

Part 2 needs four extra CZ files from `Portfolios/Full Sets Alt` on the CZ Hugging Face page
(huggingface.co/datasets/OpenSourceAP/CrossSection): `PredictorAltPorts_LiqScreen_ME_gt_NYSE20pct`,
`PredictorAltPorts_LiqScreen_NYSEonly`, `PredictorAltPorts_LiqScreen_Price_gt_5` (and optionally
`PredictorAltPorts_DecilesEW`). The test, data, periods and pass/fail rules were fixed in
`PREREGISTRATION.md` before it was run.

Results land in `output/`; `output/replication_vs_paper.md` puts our numbers next to the paper's.

## Layout

```
src/data_loaders.py     readers for JKP, CZ and Ken French files
src/pca_oos.py          rolling PCA / tangency / OOS Sharpe engine
src/run_replication.py  builds every table, writes output/
src/figures.py          Figures 4 and 5
src/paper_values.py     the paper's reported numbers, for comparison
src/part2_microcap.py   Part 2 (pre-registered): post-2005 decay, microcap share, break-even costs
src/part2b_change_and_phack.py  Part 2b: cost-aware change chosen on 1963-2005 only; 8,640-spec p-hacking demo
src/part2c_net_sharpe.py        exploratory (not pre-registered): net Sharpe across cost levels
tests/test_engine.py    unit checks (tangency identity, no look-ahead, noise vs planted alpha)
```

## Choices the paper leaves open

See `REPLICATION_NOTES.md`.
