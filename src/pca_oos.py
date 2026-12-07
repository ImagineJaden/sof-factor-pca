"""
Rolling-window PCA / max-Sharpe out-of-sample engine for
Bessembinder, Burt & Hrdlicka (2022), "Factor Returns and Out-of-Sample Alphas:
Factor Construction Matters" (SSRN 4281769).

Procedure (paper Section 3, "baseline"):
  For every month t (rolling, one-month step):
    1. In-sample (IS) window = the h months ending at t.  Universe = every factor
       with complete returns over the IS window.
    2. CAPM regression of each factor on Mkt-RF over the IS window.
       N_t = number of factors whose alpha t-stat is >= 3 (|t| by default).
    3. Eigen-decompose the IS *standardised* covariance matrix (= correlation
       matrix) and sort eigenvectors by eigenvalue.
    4. PCs = (returns / IS std) @ eigenvectors.  Keep the first n = N_t PCs.
    5. Max-Sharpe (tangency) weights on those PCs from IS moments.  IS PCs are
       uncorrelated with variance lambda_j, so w_j = mean_j / lambda_j.
    6. Apply the IS eigenvectors and weights to the next k months of factor
       returns (OOS) and compute that window's annualised Sharpe ratio.
  Report the average OOS Sharpe across all t, plus avg N_t and N_t / #factors.

Variants (paper Sections 4a/4b):
  universe="sig"  -> PCA only on factors significant in-sample (Table 4)
  n_pcs=5         -> fixed five PCs (Table 5)
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd


@dataclass
class Config:
    is_months: int                 # h: in-sample window length
    oos_months: int                # k: out-of-sample holding window
    t_cut: float = 3.0             # alpha t-stat cutoff
    two_sided: bool = True         # |t| >= cut (True) or t >= cut (False)
    universe: str = "all"          # "all" factors with full IS data, or "sig" only
    n_pcs: str | int = "sig"       # "sig" -> N_t PCs, or a fixed integer
    start: str | None = None       # first allowed IS start month, e.g. "1926-07"
    end: str | None = "2020-12"    # last month used (paper sample ends Dec 2020)
    min_factors: int = 2           # skip dates with fewer usable factors
    step: int = 1                  # months between formation dates
    eig_tol: float = 1e-10         # relative eigenvalue floor (drops null space)
    label: str = field(default="")

    def name(self) -> str:
        return self.label or f"IS: {self.is_months}; OOS: {self.oos_months}"


def capm_alpha_t(R: np.ndarray, m: np.ndarray) -> np.ndarray:
    """OLS CAPM alpha t-stats for each column of R (T x N) on market m (T,).

    Plain OLS standard errors (the paper does not mention Newey-West).
    """
    T = len(m)
    X = np.column_stack([np.ones(T), m])
    XtX_inv = np.linalg.inv(X.T @ X)
    B = XtX_inv @ X.T @ R                         # 2 x N
    resid = R - X @ B
    s2 = (resid ** 2).sum(axis=0) / (T - 2)
    se_alpha = np.sqrt(s2 * XtX_inv[0, 0])
    with np.errstate(divide="ignore", invalid="ignore"):
        return B[0] / se_alpha


def _annual_sr(x: np.ndarray) -> float:
    sd = x.std(ddof=1)
    return np.nan if sd == 0 or not np.isfinite(sd) else x.mean() / sd * np.sqrt(12)


def form_portfolio(R_is: np.ndarray, m_is: np.ndarray, cfg: Config):
    """Return (raw-factor weight vector, n_pcs_used, N_t, n_factors) from one IS window.

    R_is: (h x N) factor returns with no missing values.
    The weight vector maps raw factor returns to the portfolio return, i.e.
    r_p = R @ w_raw, so OOS returns need no further transformation.
    """
    tstats = capm_alpha_t(R_is, m_is)
    sig = (np.abs(tstats) if cfg.two_sided else tstats) >= cfg.t_cut
    N_t = int(sig.sum())
    n_factors = R_is.shape[1]

    cols = np.where(sig)[0] if cfg.universe == "sig" else np.arange(n_factors)
    n_req = N_t if cfg.n_pcs == "sig" else int(cfg.n_pcs)
    if len(cols) == 0 or n_req == 0:
        return None, 0, N_t, n_factors

    X = R_is[:, cols]
    sd = X.std(axis=0, ddof=1)
    ok = sd > 0
    cols, X, sd = cols[ok], X[:, ok], sd[ok]
    Z = X / sd                                    # scale only: keep means (needed for weights)
    C = np.cov(Z, rowvar=False, ddof=1)           # = correlation matrix of the factors
    C = np.atleast_2d(C)
    lam, V = np.linalg.eigh(C)
    order = np.argsort(lam)[::-1]
    lam, V = lam[order], V[:, order]
    rank = int((lam > cfg.eig_tol * lam[0]).sum())  # with h < N the matrix is singular
    n = min(n_req, rank)
    lam, V = lam[:n], V[:, :n]

    mu_pc = Z.mean(axis=0) @ V                    # IS mean of each PC
    w_pc = mu_pc / lam                            # tangency weights (PCs are IS-uncorrelated)
    w_raw = np.zeros(n_factors)
    w_raw[cols] = (V @ w_pc) / sd                 # back to raw factor space
    return w_raw, n, N_t, n_factors


def run(returns: pd.DataFrame, mkt: pd.Series, cfg: Config) -> pd.DataFrame:
    """Rolling OOS evaluation. Returns one row per formation date t."""
    df = returns.copy()
    if cfg.end:
        df = df.loc[: pd.Period(cfg.end, "M")]
    if cfg.start:
        df = df.loc[pd.Period(cfg.start, "M"):]
    mkt = mkt.reindex(df.index)
    keep = mkt.notna().values
    df, mkt = df.loc[keep], mkt.loc[keep]

    R = df.values
    m = mkt.values
    dates = df.index
    h, k = cfg.is_months, cfg.oos_months
    T = len(dates)

    rows = []
    for t in range(h - 1, T - k, cfg.step):       # t = last IS month; OOS = t+1 .. t+k
        win = slice(t - h + 1, t + 1)
        full = ~np.isnan(R[win]).any(axis=0)
        if full.sum() < cfg.min_factors:
            continue
        idx = np.where(full)[0]
        w, n_used, N_t, n_fac = form_portfolio(R[win][:, idx], m[win], cfg)
        if w is None:
            rows.append(dict(date=dates[t], n_factors=n_fac, N_t=N_t, n_pcs=0, sr_oos=np.nan,
                             sr_is=np.nan))
            continue
        R_oos = np.nan_to_num(R[t + 1: t + 1 + k][:, idx], nan=0.0)  # dead factor -> 0 position
        r_oos = R_oos @ w
        r_is = R[win][:, idx] @ w
        rows.append(dict(date=dates[t], n_factors=n_fac, N_t=N_t, n_pcs=n_used,
                         sr_oos=_annual_sr(r_oos), sr_is=_annual_sr(r_is),
                         mean_oos=r_oos.mean(), sd_oos=r_oos.std(ddof=1)))
    return pd.DataFrame(rows).set_index("date")


def summarize(res: pd.DataFrame) -> dict:
    """Paper-style summary of one run: avg OOS SR, avg #PCs, avg #PCs as % of factors.

    Dates with N_t = 0 have no portfolio; they are excluded from the SR average
    (the paper does not say how it treats them) and counted separately.
    """
    valid = res["sr_oos"].notna()
    return dict(
        avg_oos_sr=res.loc[valid, "sr_oos"].mean(),
        median_oos_sr=res.loc[valid, "sr_oos"].median(),
        frac_negative=(res.loc[valid, "sr_oos"] < 0).mean(),
        avg_pcs=res["n_pcs"].mean(),
        avg_pct_pcs=(res["n_pcs"] / res["n_factors"]).mean(),
        avg_is_sr=res.loc[valid, "sr_is"].mean(),
        n_dates=len(res),
        n_dates_no_portfolio=int((~valid).sum()),
        first=str(res.index.min()),
        last=str(res.index.max()),
    )


# ----------------------------------------------------------------------------
# Table 6: portfolios formed directly from factors that cleared an ORIGINAL-paper
# t-stat hurdle (CZ only), optionally using only post-original-sample months.
# ----------------------------------------------------------------------------
def run_direct(returns: pd.DataFrame, cfg: Config) -> pd.DataFrame:
    """Tangency portfolio of the factors themselves (no PCA), rolling, OOS.

    With more factors than IS months the covariance matrix is singular; we use the
    Moore-Penrose pseudo-inverse (minimum-norm tangency weights). The paper does
    not say how it handles this.
    """
    df = returns.copy()
    if cfg.end:
        df = df.loc[: pd.Period(cfg.end, "M")]
    R = df.values
    dates = df.index
    h, k = cfg.is_months, cfg.oos_months
    rows = []
    for t in range(h - 1, len(dates) - k, cfg.step):
        win = slice(t - h + 1, t + 1)
        full = ~np.isnan(R[win]).any(axis=0)
        if full.sum() < 1:
            continue
        idx = np.where(full)[0]
        X = R[win][:, idx]
        S = np.atleast_2d(np.cov(X, rowvar=False, ddof=1))
        w = np.linalg.pinv(S, rcond=1e-10) @ X.mean(axis=0)
        r_oos = np.nan_to_num(R[t + 1: t + 1 + k][:, idx], nan=0.0) @ w
        rows.append(dict(date=dates[t], n_factors=len(idx), sr_oos=_annual_sr(r_oos)))
    return pd.DataFrame(rows).set_index("date")


# ----------------------------------------------------------------------------
# Figure 5: overlapping (Jegadeesh-Titman style) strategy, compoundable returns
# ----------------------------------------------------------------------------
def overlapping_strategy(returns: pd.DataFrame, mkt: pd.Series, cfg: Config,
                         scale: str = "sum", target_vol: float | None = None) -> pd.Series:
    """Monthly return of the strategy that, in month s, averages the returns of
    all portfolios formed in months s-k .. s-1 (each held for k months).

    Tangency weights have arbitrary scale and the paper does not state its
    normalisation. scale="sum" (default) divides by |sum of weights| so each
    vintage is a "$1" portfolio; this reproduces the paper's qualitative Figure 5
    (CZ far above the market, JKP below it). scale="vol" instead scales each
    vintage to `target_vol` (default: the market's IS vol), which compounds to
    implausibly large numbers and is kept only for comparison.
    """
    df = returns.loc[: pd.Period(cfg.end, "M")] if cfg.end else returns
    mkt = mkt.reindex(df.index)
    keep = mkt.notna().values
    df, mkt = df.loc[keep], mkt.loc[keep]
    R, m, dates = df.values, mkt.values, df.index
    h, k, T = cfg.is_months, cfg.oos_months, len(df)

    contrib = np.zeros(T)
    count = np.zeros(T)
    for t in range(h - 1, T - 1):
        win = slice(t - h + 1, t + 1)
        full = ~np.isnan(R[win]).any(axis=0)
        if full.sum() < cfg.min_factors:
            continue
        idx = np.where(full)[0]
        w, *_ = form_portfolio(R[win][:, idx], m[win], cfg)
        if w is None:
            continue
        if scale == "sum":
            w = w / abs(w.sum())
        else:
            r_is = R[win][:, idx] @ w
            tv = target_vol if target_vol is not None else m[win].std(ddof=1) * np.sqrt(12)
            w = w * tv / (r_is.std(ddof=1) * np.sqrt(12))
        end = min(t + 1 + k, T)
        r = np.nan_to_num(R[t + 1:end][:, idx], nan=0.0) @ w
        contrib[t + 1:end] += r
        count[t + 1:end] += 1
    out = pd.Series(np.where(count > 0, contrib / np.maximum(count, 1), np.nan), index=dates)
    return out.dropna()
