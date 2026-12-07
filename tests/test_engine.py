"""Sanity checks for the PCA / tangency engine. Run: python tests/test_engine.py"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import pca_oos as po  # noqa: E402


def test_all_pcs_equals_tangency():
    """With every PC kept (full rank), the PC portfolio must equal the direct
    tangency portfolio Sigma^-1 mu on the raw factors (up to scale)."""
    rng = np.random.default_rng(0)
    T, N = 240, 12
    R = rng.normal(0.004, 0.03, (T, N)) + rng.normal(0, 0.02, (T, 1))
    m = rng.normal(0.006, 0.045, T)
    cfg = po.Config(T, 1, t_cut=-1e9, n_pcs=N)          # everything "significant"
    w, n, N_t, _ = po.form_portfolio(R, m, cfg)
    w_direct = np.linalg.solve(np.cov(R, rowvar=False), R.mean(0))
    cos = w @ w_direct / np.linalg.norm(w) / np.linalg.norm(w_direct)
    assert n == N and abs(cos - 1) < 1e-8, cos


def test_is_sharpe_is_max():
    """In-sample, the tangency portfolio's Sharpe must beat every single factor."""
    rng = np.random.default_rng(1)
    R = rng.normal(0.003, 0.03, (120, 20))
    m = rng.normal(0.005, 0.04, 120)
    w, *_ = po.form_portfolio(R, m, po.Config(120, 1, t_cut=-1e9, n_pcs=20))
    sr_p = (R @ w).mean() / (R @ w).std(ddof=1)
    sr_i = R.mean(0) / R.std(0, ddof=1)
    assert sr_p >= sr_i.max() - 1e-12


def test_capm_t():
    """Alpha t-stat matches statsmodels-style OLS on a known case."""
    rng = np.random.default_rng(2)
    m = rng.normal(0, 0.04, 500)
    y = 0.01 + 0.5 * m + rng.normal(0, 0.02, 500)
    t = po.capm_alpha_t(y[:, None], m)[0]
    X = np.column_stack([np.ones(500), m])
    b = np.linalg.lstsq(X, y, rcond=None)[0]
    e = y - X @ b
    se = np.sqrt(e @ e / 498 * np.linalg.inv(X.T @ X)[0, 0])
    assert abs(t - b[0] / se) < 1e-10


def test_no_lookahead():
    """Changing OOS returns must not change the weights formed at t."""
    rng = np.random.default_rng(3)
    idx = pd.period_range("1990-01", periods=200, freq="M")
    R = pd.DataFrame(rng.normal(0.003, 0.03, (200, 15)), index=idx)
    mkt = pd.Series(rng.normal(0.005, 0.04, 200), index=idx)
    cfg = po.Config(60, 12, t_cut=1.0, end=None)
    a = po.run(R, mkt, cfg)
    R2 = R.copy()
    R2.iloc[-12:] = rng.normal(0, 0.1, (12, 15))      # scramble the last 12 months
    b = po.run(R2, mkt, cfg)
    # every formation date whose OOS window ends before the scrambled block is identical
    cutoff = idx[-25]
    pd.testing.assert_series_equal(a.loc[:cutoff, "sr_oos"], b.loc[:cutoff, "sr_oos"])
    pd.testing.assert_series_equal(a["n_pcs"], b["n_pcs"])


def test_pure_noise_has_no_oos_edge():
    """If true alphas are zero, average OOS Sharpe should be near zero."""
    rng = np.random.default_rng(4)
    T, N = 900, 120
    idx = pd.period_range("1930-01", periods=T, freq="M")
    common = rng.normal(0, 0.02, (T, 5)) @ rng.normal(0, 0.5, (5, N))
    R = pd.DataFrame(common + rng.normal(0, 0.03, (T, N)), index=idx)
    mkt = pd.Series(rng.normal(0.005, 0.045, T), index=idx)
    s = po.summarize(po.run(R, mkt, po.Config(60, 36, end=None, step=3)))
    assert abs(s["avg_oos_sr"]) < 0.35, s


def test_planted_alpha_is_found():
    """If some factors carry real, persistent alpha, OOS Sharpe should be clearly positive."""
    rng = np.random.default_rng(5)
    T, N = 900, 120
    idx = pd.period_range("1930-01", periods=T, freq="M")
    alpha = np.where(np.arange(N) < 30, 0.006, 0.0)
    R = pd.DataFrame(alpha + rng.normal(0, 0.03, (T, N)), index=idx)
    mkt = pd.Series(rng.normal(0.005, 0.045, T), index=idx)
    # Baseline (PCA on all factors): PCs are ordered by variance, not alpha, so with
    # independent factors the first N_t PCs only partly capture the alpha -> modest edge.
    s_all = po.summarize(po.run(R, mkt, po.Config(120, 36, end=None, step=3)))
    assert s_all["avg_oos_sr"] > 0.2, s_all
    # PCA on significant factors only (Table 4 variant) targets the alpha directly.
    s_sig = po.summarize(po.run(R, mkt, po.Config(120, 36, end=None, step=3, universe="sig")))
    assert s_sig["avg_oos_sr"] > 1.0 and s_sig["avg_oos_sr"] > s_all["avg_oos_sr"], s_sig


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok ", name)
