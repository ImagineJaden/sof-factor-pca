"""
Part 2b (PREREGISTRATION.md, Amendment 1)

A. A legitimate change: cost-aware variants of the BBH strategy, chosen on 1963-2005 only,
   then tested once on 2006-2025 / 2021-2025 with the original pass/fail rules.
B. A deliberate p-hacking demonstration: search many after-the-fact specifications on
   2006-2020, pick a "pass", then reveal its 2021-2025 holdout.

Usage:  python src/part2b_change_and_phack.py
"""
from __future__ import annotations

import itertools
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pca_oos as po                       # noqa: E402
from part2_microcap import load_sets, stats, SR_BAR, COST_BAR, TAU_PRIMARY, END  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output"


# ----------------------------------------------------------------------------
# weights at every formation month t (held in t+1)
# ----------------------------------------------------------------------------
def weights_path(returns: pd.DataFrame, mkt: pd.Series, h: int, t_cut: float, method: str,
                 form_start: str | None = None, end: str = END) -> tuple[pd.DataFrame, pd.DataFrame]:
    """method: 'pca_sig' (BBH: N_t PCs), 'pca5' (first 5 PCs), '1n' (equal weight on
    significant factors, signed by alpha). Returns (W, R): W[t] = weights formed at t
    (sum|w| = 1, zeros if no position), R = factor returns on the same calendar."""
    df = returns.loc[: pd.Period(end, "M")]
    mk = mkt.reindex(df.index)
    keep = mk.notna().values
    df, mk = df.loc[keep], mk.loc[keep]
    R, m, dates = df.values, mk.values, df.index
    N = R.shape[1]
    cfg = po.Config(h, 1, t_cut=t_cut, n_pcs="sig" if method == "pca_sig" else 5)
    t0 = h - 1 if form_start is None else max(h - 1, int(np.searchsorted(dates, pd.Period(form_start, "M"))))
    W = np.zeros((len(dates), N))
    for t in range(t0, len(dates) - 1):
        win = slice(t - h + 1, t + 1)
        full = ~np.isnan(R[win]).any(axis=0)
        if full.sum() < 2:
            continue
        idx = np.where(full)[0]
        X = R[win][:, idx]
        if method == "1n":
            tst = po.capm_alpha_t(X, m[win])
            sig = np.abs(tst) >= t_cut
            if sig.any():
                W[t, idx[sig]] = np.sign(tst[sig]) / sig.sum()
        else:
            w, *_ = po.form_portfolio(X, m[win], cfg)
            if w is not None and np.abs(w).sum() > 0:
                W[t, idx] = w / np.abs(w).sum()
    W = pd.DataFrame(W, index=dates, columns=df.columns)
    W.iloc[: t0] = np.nan
    return W, df


def evaluate(W: pd.DataFrame, R: pd.DataFrame, smooth: int, tau: float, start: str, end: str) -> dict:
    """Hold the (optionally smoothed) weights formed at t during t+1; stats over holding months [start, end]."""
    Ws = W.rolling(smooth, min_periods=smooth).mean() if smooth > 1 else W
    valid = Ws.notna().all(axis=1).values                 # formation month has a defined weight vector
    g = Ws.abs().sum(axis=1).values
    A = Ws.fillna(0.0).values / np.where(g > 0, g, 1.0)[:, None]   # sum|w| = 1 (or all zeros = cash)
    Rn = R.fillna(0.0).values
    # holding month k+1 uses weights formed at k
    ret = (Rn[1:] * A[:-1]).sum(axis=1)
    realloc = np.r_[np.nan, np.abs(A[1:-1] - A[:-2]).sum(axis=1)]
    gross = np.abs(A[:-1]).sum(axis=1)
    ok = valid[:-1] & np.r_[False, valid[:-2]]           # need weights at k and k-1
    s = pd.DataFrame({"ret": ret, "realloc": realloc, "gross": gross}, index=R.index[1:])[ok]
    s = s.loc[pd.Period(start, "M"): pd.Period(end, "M")]
    if len(s) < 24 or s["ret"].std() == 0:
        return dict(sr=np.nan, mean_bp=np.nan, breakeven_pct=np.nan, realloc_pct=np.nan, n=len(s))
    vol = (2 * s["realloc"] + 2 * tau * s["gross"]).mean()
    st = stats(s["ret"])
    return dict(sr=st["sr"], sr_lo=st["sr_lo"], sr_hi=st["sr_hi"], mean_bp=st["mean_bp"],
                breakeven_pct=s["ret"].mean() / vol * 100, realloc_pct=s["realloc"].mean() * 100, n=len(s))


# ----------------------------------------------------------------------------
# A. legitimate change
# ----------------------------------------------------------------------------
VARIANTS = {"V0": ("pca_sig", 1), "V1": ("pca_sig", 12), "V2": ("1n", 1), "V3": ("1n", 12)}


def part_a(sets, mkt):
    cz = sets["CZ-all"]
    paths = {(meth, h): weights_path(cz, mkt, h, 3.0, meth) for meth in ("pca_sig", "1n") for h in (120, 60)}
    rows = []
    for v, (meth, sm) in VARIANTS.items():
        for h in (120, 60):
            W, R = paths[(meth, h)]
            for p, (a, b) in {"1963-2005 (design)": ("1963-01", "2005-12"),
                              "2006-2025 (test)": ("2006-01", "2025-12"),
                              "2021-2025 (holdout)": ("2021-01", "2025-12")}.items():
                rows.append(dict(variant=v, IS=h, period=p, **evaluate(W, R, sm, TAU_PRIMARY, a, b)))
    T = pd.DataFrame(rows)

    # selection on 1963-2005 only (pre-registered rule)
    d = T[T.period == "1963-2005 (design)"]
    ok = d.groupby("variant")["sr"].min() > SR_BAR
    score = d.groupby("variant")["breakeven_pct"].mean()[ok]
    chosen = score.idxmax()

    verdict = []
    for h in (120, 60):
        x = T[(T.variant == chosen) & (T.IS == h)].set_index("period")
        sr_post, sr_hold = x.loc["2006-2025 (test)", "sr"], x.loc["2021-2025 (holdout)", "sr"]
        be = x.loc["2006-2025 (test)", "breakeven_pct"]
        verdict.append(dict(variant=chosen, IS=h, sr_2006_2025=sr_post, rule1a=sr_post > SR_BAR,
                            sr_holdout=sr_hold, rule1b=sr_hold > 0, breakeven_pct=be, rule2=be > COST_BAR * 100))
    V = pd.DataFrame(verdict)
    V["pass"] = V[["rule1a", "rule1b", "rule2"]].all(axis=1)
    return T, score, chosen, V


# ----------------------------------------------------------------------------
# B. p-hacking demonstration
# ----------------------------------------------------------------------------
GRID = dict(dataset=["CZ-all", "CZ-exMicro", "CZ-NYSE", "CZ-Px5", "JKP EW"], IS=[36, 60, 120, 180],
            t_cut=[2.0, 3.0, 4.0], method=["pca_sig", "pca5", "1n"])
POST = dict(smooth=[1, 6, 12, 24], tau=[0.05, 0.10, 0.20, 0.40], start=["2006-01", "2009-01", "2012-01"])

_SETS, _MKT = None, None


def _init(sets, mkt):
    global _SETS, _MKT
    _SETS, _MKT = sets, mkt


def _one(base):
    ds, h, tc, meth = base
    W, R = weights_path(_SETS[ds], _MKT, h, tc, meth, form_start="2003-01")
    out = []
    for sm, tau, st in itertools.product(POST["smooth"], POST["tau"], POST["start"]):
        sel = evaluate(W, R, sm, tau, st, "2020-12")
        hold = evaluate(W, R, sm, tau, "2021-01", "2025-12")
        out.append(dict(dataset=ds, IS=h, t_cut=tc, method=meth, smooth=sm, tau=tau, start=st,
                        sr_sel=sel["sr"], be_sel=sel["breakeven_pct"],
                        sr_hold=hold["sr"], be_hold=hold["breakeven_pct"],
                        sr_hold_lo=hold.get("sr_lo"), sr_hold_hi=hold.get("sr_hi")))
    return out


def part_b(sets, mkt):
    bases = list(itertools.product(*GRID.values()))
    rows = []
    with ProcessPoolExecutor(max_workers=2, initializer=_init, initargs=(sets, mkt)) as ex:
        for r in ex.map(_one, bases):
            rows.extend(r)
    G = pd.DataFrame(rows)
    G["pass_sel"] = (G.sr_sel > SR_BAR) & (G.be_sel > COST_BAR * 100)
    G["pass_hold"] = (G.sr_hold > SR_BAR) & (G.be_hold > COST_BAR * 100)
    return G


# ----------------------------------------------------------------------------
def main():
    sets, mkt = load_sets(ROOT / "data" / "raw")
    T, score, chosen, V = part_a(sets, mkt)
    T.to_csv(OUT / "part2b_A_variants.csv", index=False)
    V.to_csv(OUT / "part2b_A_verdict.csv", index=False)
    print(T.round(2).to_string(index=False))
    print("\nDesign-period score (avg break-even %, tau=40%):\n", score.round(3), "\nChosen:", chosen)
    print(V.round(2).to_string(index=False))

    G = part_b(sets, mkt)
    G.to_csv(OUT / "part2b_B_phack_grid.csv", index=False)
    n, n_pass = len(G), int(G.pass_sel.sum())
    passing = G[G.pass_sel].sort_values("sr_sel", ascending=False)
    lines = [f"Specifications tried: {n}", f"'Pass' on 2006-2020: {n_pass} ({n_pass / n:.1%})"]
    if n_pass:
        best = passing.iloc[0]
        lines += ["Best-looking pass (what a p-hacker would report):", best.to_string(),
                  f"Of the {n_pass} passes, also pass in 2021-2025 holdout: {int(passing.pass_hold.sum())}",
                  f"Passes by tau: {passing.tau.value_counts().sort_index().to_dict()}",
                  f"Median holdout SR of passes: {passing.sr_hold.median():.2f} "
                  f"(vs median selection SR {passing.sr_sel.median():.2f})"]
    txt = "\n".join(lines)
    print("\n" + txt)

    md = ["# Part 2b results (PREREGISTRATION.md, Amendment 1)\n",
          "## A. Legitimate change: variants on CZ-all (tau = 40%)\n", T.round(2).to_markdown(index=False), "\n",
          "Design-period score (1963-2005 avg break-even %, eligible variants):\n",
          score.round(3).to_frame("avg_breakeven_pct").to_markdown(), f"\n\nChosen on 1963-2005 data: **{chosen}**\n",
          "### Verdict for the chosen variant\n", V.round(2).to_markdown(index=False), "\n",
          "## B. P-hacking demonstration\n", "```\n" + txt + "\n```\n",
          "### Top 10 'passes' on 2006-2020 and what happened in 2021-2025\n",
          passing.head(10).round(2).to_markdown(index=False) if n_pass else "(none)", "\n"]
    (OUT / "part2b_results.md").write_text("\n".join(md))


if __name__ == "__main__":
    main()
