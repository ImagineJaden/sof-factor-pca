"""Exploratory (not pre-registered): net-of-cost Sharpe of V0 (BBH baseline) vs V3 (chosen change)
on CZ-all, 2006-2025, across one-way cost levels, tau = 40%. Usage: python src/part2c_net_sharpe.py"""
import sys
from pathlib import Path
import numpy as np
import pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parent))
from part2_microcap import load_sets  # noqa: E402
from part2b_change_and_phack import weights_path  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output"
sets, mkt = load_sets(ROOT / "data" / "raw")
COSTS = np.round(np.arange(0, 0.01001, 0.0005), 4)
rows = []
for meth, sm, name in (("pca_sig", 1, "V0 BBH baseline"), ("1n", 12, "V3 1/N, 12m smoothing")):
    for h in (120, 60):
        W, R = weights_path(sets["CZ-all"], mkt, h, 3.0, meth)
        Ws = W.rolling(sm, min_periods=sm).mean() if sm > 1 else W
        g = Ws.abs().sum(axis=1).values
        A = Ws.fillna(0.0).values / np.where(g > 0, g, 1.0)[:, None]
        ret = (R.fillna(0.0).values[1:] * A[:-1]).sum(axis=1)
        vol = np.r_[np.nan, 2 * np.abs(A[1:-1] - A[:-2]).sum(axis=1)] + 2 * 0.4 * np.abs(A[:-1]).sum(axis=1)
        s = pd.DataFrame({"ret": ret, "vol": vol}, index=R.index[1:]).loc["2006-01":"2025-12"]
        for c in COSTS:
            net = s["ret"] - c * s["vol"]
            rows.append(dict(strategy=name, IS=h, one_way_cost_pct=c * 100,
                             net_sr=net.mean() / net.std() * np.sqrt(12), net_mean_bp=net.mean() * 1e4))
D = pd.DataFrame(rows)
D.to_csv(OUT / "part2c_net_sharpe_curve.csv", index=False)
T = D[D.one_way_cost_pct.round(3).isin([0, 0.1, 0.25, 0.5, 1.0])].pivot_table(
    index=["strategy", "IS"], columns="one_way_cost_pct", values="net_sr")
T.to_csv(OUT / "part2c_net_sharpe.csv")
print(T.round(2).to_markdown())

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
fig, ax = plt.subplots(figsize=(6.8, 2.5))
style = {("V0 BBH baseline", 120): ("#1d4ed8", "-"), ("V0 BBH baseline", 60): ("#1d4ed8", "--"),
         ("V3 1/N, 12m smoothing", 120): ("#d97706", "-"), ("V3 1/N, 12m smoothing", 60): ("#d97706", "--")}
lab = {"V0 BBH baseline": "V0: BBH", "V3 1/N, 12m smoothing": "V3: 1/N, smoothed"}
for (n, h), (c, ls) in style.items():
    d = D[(D.strategy == n) & (D.IS == h)]
    ax.plot(d.one_way_cost_pct, d.net_sr, color=c, ls=ls, lw=1.6, label=f"{lab[n]}, {h}m")
ax.axhline(0, color="#111", lw=0.6)
ax.axhline(0.5, color="#6b7280", lw=0.8, ls=":")
ax.axvline(1.0, color="#6b7280", lw=0.8, ls=":")
ax.text(0.3, 0.6, "Sharpe bar 0.5", ha="left", fontsize=7.5, color="#374151")
ax.text(0.97, -2.6, "cost bar 1%", ha="right", fontsize=7.5, color="#374151")
ax.set_ylim(-3, 1.6); ax.set_xlim(0, 1.0)
ax.set_xlabel("One-way trading cost (%)", fontsize=8.5); ax.set_ylabel("Net Sharpe, 2006–2025", fontsize=8.5)
ax.tick_params(labelsize=8)
ax.spines[["top", "right"]].set_visible(False)
ax.legend(frameon=False, fontsize=7.5, ncol=2, loc="upper right")
fig.tight_layout()
fig.savefig(OUT / "part2c_net_sharpe.png", dpi=220)
