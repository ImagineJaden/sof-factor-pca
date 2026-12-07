"""Figures 4 and 5 of the paper (time variation; cumulative returns)."""
from __future__ import annotations

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np               # noqa: E402
import pandas as pd              # noqa: E402

import pca_oos as po             # noqa: E402

COLORS = {"sig": "#2563eb", "five": "#d97706", "max": "#9ca3af"}


def _ts(index):
    return index.to_timestamp() if hasattr(index, "to_timestamp") else index


def fig4(details: dict, mkt: pd.Series, end: str, out: Path, kw: dict):
    """Rolling OOS Sharpe (IS 60, OOS 36): N_t PCs vs. first five PCs, by dataset."""
    names = [n for n in ("CZ", "JKP", "CZ_EW", "JKP_EW", "CZ_VW", "JKP_VW") if n in details]
    if not names:
        return
    fig, axes = plt.subplots(len(names), 1, figsize=(9, 2.3 * len(names)), sharex=True)
    axes = np.atleast_1d(axes)
    for ax, name in zip(axes, names):
        base = details[name]["IS: 60; OOS: 36"]
        five = po.run(_dataset_from_detail(name), mkt, po.Config(60, 36, end=end, n_pcs=5, **kw)) \
            if _DATA.get(name) is not None else None
        s = base["sr_oos"].rolling(12, min_periods=6).mean()
        ax.plot(_ts(s.index), s.values, color=COLORS["sig"], lw=1.2, label="N_t PCs (t ≥ 3)")
        if five is not None:
            f = five["sr_oos"].rolling(12, min_periods=6).mean()
            ax.plot(_ts(f.index), f.values, color=COLORS["five"], lw=1.0, label="first 5 PCs")
        ax.axhline(0, color="#111", lw=0.6)
        ax.set_ylabel("OOS SR")
        ax.set_title(name, loc="left", fontsize=10)
        ax.spines[["top", "right"]].set_visible(False)
    axes[0].legend(frameon=False, fontsize=8, loc="upper left")
    fig.suptitle("Rolling OOS Sharpe ratio by formation date (IS 60m, OOS 36m; 12-month smoothing)",
                 fontsize=10)
    fig.tight_layout()
    fig.savefig(out / "fig4_time_variation.png", dpi=160)
    plt.close(fig)


_DATA: dict[str, pd.DataFrame] = {}


def register(sets: dict[str, pd.DataFrame]):
    _DATA.update(sets)


def _dataset_from_detail(name):
    return _DATA[name]


def fig5(sets: dict, mkt: pd.Series, end: str, out: Path, kw: dict, start="1963-01"):
    """Cumulative $1 in overlapping OOS strategies (IS 120m) vs. market, from 1963."""
    names = [n for n in ("CZ", "JKP") if n in sets]
    fig, axes = plt.subplots(1, len(names), figsize=(5.5 * len(names), 3.8), sharey=True)
    axes = np.atleast_1d(axes)
    series = {}
    for ax, name in zip(axes, names):
        for k, c in zip((1, 36, 60, 120), ("#111827", "#2563eb", "#059669", "#d97706")):
            r = po.overlapping_strategy(sets[name], mkt, po.Config(120, k, end=end, **kw))
            r = r.loc[pd.Period(start, "M"):]
            series[(name, k)] = r
            ax.plot(_ts(r.index), (1 + r).cumprod(), color=c, lw=1.1, label=f"hold {k}m")
        mk = mkt.loc[pd.Period(start, "M"): pd.Period(end, "M")]
        ax.plot(_ts(mk.index), (1 + mk).cumprod(), color="#9ca3af", lw=1.1, ls="--", label="Mkt-RF")
        ax.set_yscale("log")
        ax.set_title(f"{name} factors", loc="left", fontsize=10)
        ax.spines[["top", "right"]].set_visible(False)
    axes[0].legend(frameon=False, fontsize=8)
    axes[0].set_ylabel("Growth of $1 (log scale)")
    fig.suptitle("Overlapping OOS PC strategies (IS 120m; weights scaled to sum to 1) vs. Mkt-RF, from 1963", fontsize=10)
    fig.tight_layout()
    fig.savefig(out / "fig5_cumulative.png", dpi=160)
    plt.close(fig)
    pd.DataFrame({f"{n}_hold{k}": s for (n, k), s in series.items()}).to_csv(out / "fig5_strategy_returns.csv")
