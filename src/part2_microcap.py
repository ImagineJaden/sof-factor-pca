"""
Part 2: does the BBH edge survive after 2005, how much of it is microcaps, and can it pay
microcap trading costs?  Every rule and setting here is fixed in PREREGISTRATION.md.

Usage:  python src/part2_microcap.py
Writes output/part2_*.csv, output/part2_results.md and output/part2_*.png
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import data_loaders as dl  # noqa: E402
import pca_oos as po       # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output"
END = "2025-12"
WINDOWS = (120, 60)
TAUS = (0.2, 0.4, 0.6)
TAU_PRIMARY = 0.4
SR_BAR, COST_BAR = 0.5, 0.010
PERIODS = {
    "1963-2005": ("1963-01", "2005-12"),
    "2006-2020": ("2006-01", "2020-12"),
    "2006-2025": ("2006-01", "2025-12"),
    "2021-2025 (holdout)": ("2021-01", "2025-12"),
}


# ----------------------------------------------------------------------------
def load_sets(raw: Path) -> tuple[dict[str, pd.DataFrame], pd.Series]:
    f = dl.discover(raw)
    mkt = dl.load_ff_market(f["ff"])["mkt_rf"]
    doc = dl.load_cz_signaldoc(f["cz_signaldoc"])
    preds = set(doc.index[doc["cat_signal"].astype(str).str.lower() == "predictor"])

    def keep(df):
        return df[[c for c in df.columns if c in preds]]

    alt = lambda pat: dl.find_file(raw, pat)  # noqa: E731
    sets = {
        "CZ-all": keep(dl.load_cz_wide(f["cz_op"])),
        "CZ-exMicro": keep(dl.load_cz_altports(alt(r"LiqScreen_ME_gt_NYSE20pct"))),
        "CZ-NYSE": keep(dl.load_cz_altports(alt(r"LiqScreen_NYSEonly"))),
        "CZ-Px5": keep(dl.load_cz_altports(alt(r"LiqScreen_Price_gt_5"))),
        "JKP capped-VW": dl.load_jkp(f["jkp_vw_cap"]),
        "JKP EW": dl.load_jkp(f["jkp_ew"]),
        "JKP VW": dl.load_jkp(f["jkp_vw"]),
    }
    return sets, mkt


# ----------------------------------------------------------------------------
def monthly_strategy(returns: pd.DataFrame, mkt: pd.Series, h: int, end: str = END) -> pd.DataFrame:
    """BBH baseline weights formed at t from the h months ending at t, held in t+1.

    Weights live on the full column set and are scaled to sum(|w|) = 1.
    Returns a DataFrame indexed by holding month with gross return, reallocation
    turnover sum|w_t - w_{t-1}|, gross exposure, N_t and #PCs.
    """
    df = returns.loc[: pd.Period(end, "M")]
    mk = mkt.reindex(df.index)
    keep = mk.notna().values
    df, mk = df.loc[keep], mk.loc[keep]
    R, m, dates = df.values, mk.values, df.index
    N = R.shape[1]
    cfg = po.Config(h, 1)

    rows, w_prev = [], np.zeros(N)
    for t in range(h - 1, len(dates) - 1):
        win = slice(t - h + 1, t + 1)
        full = ~np.isnan(R[win]).any(axis=0)
        w = np.zeros(N)
        n_pcs = N_t = 0
        if full.sum() >= 2:
            idx = np.where(full)[0]
            w_sub, n_pcs, N_t, _ = po.form_portfolio(R[win][:, idx], m[win], cfg)
            if w_sub is not None and np.abs(w_sub).sum() > 0:
                w[idx] = w_sub / np.abs(w_sub).sum()
        r_next = np.nan_to_num(R[t + 1], nan=0.0) @ w
        rows.append(dict(month=dates[t + 1], ret=r_next,
                         realloc=np.abs(w - w_prev).sum(), gross=np.abs(w).sum(),
                         N_t=N_t, n_pcs=n_pcs))
        w_prev = w
    out = pd.DataFrame(rows).set_index("month")
    out.iloc[0, out.columns.get_loc("realloc")] = np.nan  # first month: initial build, not turnover
    return out


def volume(s: pd.DataFrame, tau: float) -> pd.Series:
    """One-way dollar volume per $1 gross exposure (PREREGISTRATION.md cost model)."""
    return s["realloc"] * 2 + s["gross"] * 2 * tau


def stats(r: pd.Series) -> dict:
    r = r.dropna()
    n = len(r)
    sr_m = r.mean() / r.std(ddof=1)
    se_m = np.sqrt((1 + 0.5 * sr_m ** 2) / n)          # Lo (2002), iid
    return dict(n=n, mean_bp=r.mean() * 1e4, sr=sr_m * np.sqrt(12),
                sr_lo=(sr_m - 1.96 * se_m) * np.sqrt(12), sr_hi=(sr_m + 1.96 * se_m) * np.sqrt(12),
                t=r.mean() / (r.std(ddof=1) / np.sqrt(n)))


def sub(s, a, b):
    return s.loc[pd.Period(a, "M"): pd.Period(b, "M")]


# ----------------------------------------------------------------------------
def main():
    OUT.mkdir(exist_ok=True)
    sets, mkt = load_sets(ROOT / "data" / "raw")
    strat = {(n, h): monthly_strategy(d, mkt, h) for n, d in sets.items() for h in WINDOWS}

    # --- Table A: Sharpe by period -------------------------------------------
    rows = []
    for (n, h), s in strat.items():
        for p, (a, b) in PERIODS.items():
            st = stats(sub(s["ret"], a, b))
            rows.append(dict(dataset=n, IS=h, period=p, **st))
    A = pd.DataFrame(rows)
    A.to_csv(OUT / "part2_sharpe_by_period.csv", index=False)

    # --- Table B: turnover and break-even cost --------------------------------
    rows = []
    for (n, h), s in strat.items():
        for p in ("1963-2005", "2006-2025", "2021-2025 (holdout)"):
            x = sub(s, *PERIODS[p])
            row = dict(dataset=n, IS=h, period=p, mean_bp=x["ret"].mean() * 1e4,
                       realloc_pct=x["realloc"].mean() * 100)
            for tau in TAUS:
                v = volume(x, tau).mean()
                row[f"volume_tau{int(tau*100)}_pct"] = v * 100
                row[f"breakeven_tau{int(tau*100)}_pct"] = x["ret"].mean() / v * 100
            rows.append(row)
    B = pd.DataFrame(rows)
    B.to_csv(OUT / "part2_costs.csv", index=False)

    # --- Pass/fail (pre-registered) -------------------------------------------
    verdict = []
    for h in WINDOWS:
        a = A[(A.dataset == "CZ-all") & (A.IS == h)].set_index("period")
        b = B[(B.dataset == "CZ-all") & (B.IS == h)].set_index("period")
        sr_post, sr_hold = a.loc["2006-2025", "sr"], a.loc["2021-2025 (holdout)", "sr"]
        be = b.loc["2006-2025", f"breakeven_tau{int(TAU_PRIMARY*100)}_pct"] / 100
        verdict.append(dict(IS=h, sr_2006_2025=sr_post, rule1a=sr_post > SR_BAR,
                            sr_holdout=sr_hold, rule1b=sr_hold > 0,
                            breakeven_pct=be * 100, rule2=be > COST_BAR))
    V = pd.DataFrame(verdict).set_index("IS")
    V["pass"] = V[["rule1a", "rule1b", "rule2"]].all(axis=1)
    V.to_csv(OUT / "part2_verdict.csv")

    # --- How robust is the cost verdict? (no new parameters: algebra on Table B)
    # Even with ZERO reallocation, volume = 2*tau, so c* = mean / (2*tau). The largest
    # within-factor turnover that could still clear the 1% bar is tau_max = mean / (2 * 1%).
    R = B[B.period == "2006-2025"][["dataset", "IS", "mean_bp", "realloc_pct"]].copy()
    R["breakeven_if_no_realloc_tau40_pct"] = R["mean_bp"] / 1e4 / (2 * TAU_PRIMARY) * 100
    R["max_tau_to_clear_1pct_if_no_realloc_pct"] = R["mean_bp"] / 1e4 / (2 * COST_BAR) * 100
    R.to_csv(OUT / "part2_cost_robustness.csv", index=False)

    # --- Microcap share of the edge -------------------------------------------
    rows = []
    for h in WINDOWS:
        for p in PERIODS:
            al = A[(A.dataset == "CZ-all") & (A.IS == h) & (A.period == p)].iloc[0]
            ex = A[(A.dataset == "CZ-exMicro") & (A.IS == h) & (A.period == p)].iloc[0]
            rows.append(dict(IS=h, period=p, sr_all=al.sr, sr_exMicro=ex.sr,
                             mean_all_bp=al.mean_bp, mean_exMicro_bp=ex.mean_bp,
                             share_of_mean_from_micro=1 - ex.mean_bp / al.mean_bp))
    M = pd.DataFrame(rows)
    M.to_csv(OUT / "part2_microcap_share.csv", index=False)

    # --- Markdown --------------------------------------------------------------
    piv = A.pivot_table(index=["dataset", "IS"], columns="period", values="sr")[list(PERIODS)]
    piv = piv.reindex([(n, h) for n in sets for h in WINDOWS])
    md = ["# Part 2 results (rules fixed in PREREGISTRATION.md)\n",
          "## Annualised Sharpe of the monthly-rebalanced BBH strategy, gross of costs\n",
          piv.round(2).to_markdown(), "\n",
          "## Holdout 2021–2025: Sharpe with 95% interval\n",
          A[A.period == "2021-2025 (holdout)"][["dataset", "IS", "sr", "sr_lo", "sr_hi", "mean_bp"]]
          .round(2).to_markdown(index=False), "\n",
          "## Microcap share (CZ-all vs CZ-exMicro)\n", M.round(2).to_markdown(index=False), "\n",
          "## Turnover and break-even one-way cost (%)\n", B.round(2).to_markdown(index=False), "\n",
          "## Cost robustness: break-even even with zero reallocation, 2006-2025\n",
          R.round(2).to_markdown(index=False), "\n",
          "## Verdict\n", V.round(2).to_markdown(), "\n"]
    (OUT / "part2_results.md").write_text("\n".join(md))
    figures(strat)
    print("\n".join(md))


def figures(strat):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(1, 2, figsize=(11, 3.8), sharey=False)
    colors = {"CZ-all": "#1d4ed8", "CZ-exMicro": "#d97706", "JKP capped-VW": "#6b7280"}
    for ax, h in zip(axes, WINDOWS):
        for n, c in colors.items():
            r = sub(strat[(n, h)]["ret"], "1963-01", END)
            r = r / r.loc[:"2005-12"].std() * 0.10 / np.sqrt(12)       # 10% vol pre-2006, for comparability
            ax.plot(r.index.to_timestamp(), np.log((1 + r).cumprod()), color=c, lw=1.2, label=n)
        for y, lab in ((2006, "2006"), (2021, "holdout")):
            ax.axvline(pd.Timestamp(f"{y}-01-01"), color="#111", lw=0.6, ls=":")
        ax.set_title(f"IS {h} months", loc="left", fontsize=10)
        ax.spines[["top", "right"]].set_visible(False)
    axes[0].set_ylabel("log growth of $1\n(each scaled to 10% vol, 1963–2005)")
    axes[0].legend(frameon=False, fontsize=8)
    fig.suptitle("Monthly-rebalanced BBH strategy, gross of costs: all stocks vs. microcaps removed", fontsize=10)
    fig.tight_layout()
    fig.savefig(OUT / "part2_cumulative.png", dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    main()
