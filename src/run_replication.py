"""
Replicate the main tables of Bessembinder, Burt & Hrdlicka (2022).

Usage
-----
    python src/run_replication.py                 # everything available in data/raw
    python src/run_replication.py --tables 1 2    # just Tables 1 and 2
    python src/run_replication.py --end 2020-12   # paper sample (default)

Outputs go to output/: one CSV per table, a markdown file comparing ours with
the paper's numbers, and figures.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import data_loaders as dl  # noqa: E402
import pca_oos as po       # noqa: E402
import paper_values as pv  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
WINDOWS = [(120, 120), (120, 60), (120, 36), (60, 60), (60, 36), (36, 36)]


# ----------------------------------------------------------------------------
def load_all(raw_dir: Path) -> tuple[dict[str, pd.DataFrame], pd.Series, pd.DataFrame | None]:
    files = dl.discover(raw_dir)
    print("Files found:")
    for k, v in files.items():
        print(f"  {k:15s} {v.name if v else '-- missing --'}")
    if files["ff"] is None:
        sys.exit("Ken French F-F_Research_Data_Factors file is required (market factor).")
    mkt = dl.load_ff_market(files["ff"])["mkt_rf"]

    sets: dict[str, pd.DataFrame] = {}
    doc = None
    if files["jkp_vw_cap"]:
        sets["JKP"] = dl.load_jkp(files["jkp_vw_cap"])
    if files["jkp_ew"]:
        sets["JKP_EW"] = dl.load_jkp(files["jkp_ew"])
    if files["jkp_vw"]:
        sets["JKP_VW"] = dl.load_jkp(files["jkp_vw"])
    if files["cz_op"]:
        cz = dl.load_cz_wide(files["cz_op"])
        if files["cz_signaldoc"]:
            doc = dl.load_cz_signaldoc(files["cz_signaldoc"])
            cz = restrict_cz_predictors(cz, doc)
        sets["CZ"] = cz
    if files["cz_deciles_ew"]:
        sets["CZ_EW"] = restrict_cz_predictors(dl.load_cz_altports(files["cz_deciles_ew"]), doc)
    if files["cz_deciles_vw"]:
        sets["CZ_VW"] = restrict_cz_predictors(dl.load_cz_altports(files["cz_deciles_vw"]), doc)
    return sets, mkt, doc


def restrict_cz_predictors(cz: pd.DataFrame, doc: pd.DataFrame | None) -> pd.DataFrame:
    """Keep CZ 'Predictor' signals (clear + likely in the original paper), as in BBH."""
    if doc is None:
        return cz
    if "cat_signal" in doc.columns:
        keep = doc.index[doc["cat_signal"].astype(str).str.lower().eq("predictor")]
    else:
        keep = doc.index
    cols = [c for c in cz.columns if c in set(keep)]
    return cz[cols] if cols else cz


# ----------------------------------------------------------------------------
def table1(sets: dict[str, pd.DataFrame], mkt: pd.Series, doc: pd.DataFrame | None, end: str) -> pd.DataFrame:
    """Summary statistics (paper Table 1)."""
    out = {}
    for name in ("CZ", "JKP"):
        if name not in sets:
            continue
        df = sets[name].loc[:end]
        df = df.loc[:, df.notna().any()]
        mk = mkt.reindex(df.index)
        tstats, irs, alphas = [], [], []
        for c in df.columns:
            s = pd.concat([df[c], mk], axis=1).dropna()
            if len(s) < 24:
                continue
            y, x = s.iloc[:, 0].values, s.iloc[:, 1].values
            X = np.column_stack([np.ones(len(x)), x])
            b, *_ = np.linalg.lstsq(X, y, rcond=None)
            e = y - X @ b
            s2 = e @ e / (len(y) - 2)
            se = np.sqrt(s2 * np.linalg.inv(X.T @ X)[0, 0])
            tstats.append(b[0] / se)
            alphas.append(b[0])
            irs.append(b[0] / e.std(ddof=1))
        corr = df.corr(min_periods=36).values
        iu = np.triu_indices_from(corr, 1)
        years = df.groupby(df.index.year).apply(lambda g: g.notna().any().sum())
        row = {
            "Database start year": int(df.dropna(how="all").index.min().year),
            "Database end year": int(df.dropna(how="all").index.max().year),
            "Total number of factors": df.shape[1],
            "Average number of factors per year": round(years.mean(), 1),
            "Average IR relative to CAPM": round(float(np.mean(irs)), 2),
            "Average alpha t-stat": round(float(np.mean(tstats)), 2),
            "Average pairwise correlation": round(float(np.nanmean(corr[iu])), 3),
            "Number of factors with positive alpha": int(np.sum(np.array(alphas) > 0)),
        }
        if name == "CZ" and doc is not None and "stock_weight" in doc.columns:
            w = doc.reindex(df.columns)["stock_weight"].astype(str).str.upper()
            row["Number of EW"] = int(w.str.contains("EW").sum())
            row["Number of VW"] = int(w.str.contains("VW").sum())
        if name == "CZ" and doc is not None and "ls_quantile" in doc.columns:
            q = pd.to_numeric(doc.reindex(df.columns)["ls_quantile"], errors="coerce")
            row["Average number of quantiles"] = round(float((1 / q).mean()), 2) if q.max() <= 1 else round(float(q.mean()), 2)
        out[name] = row
    return pd.DataFrame(out)


def grid(data: pd.DataFrame, mkt: pd.Series, end: str, **kw) -> pd.DataFrame:
    """Run all six (IS, OOS) window pairs for one dataset."""
    rows, detail = {}, {}
    for h, k in WINDOWS:
        cfg = po.Config(is_months=h, oos_months=k, end=end, **kw)
        res = po.run(data, mkt, cfg)
        rows[cfg.name()] = po.summarize(res)
        detail[cfg.name()] = res
    return pd.DataFrame(rows).T, detail


def fmt(x, d=2):
    return "" if x is None or (isinstance(x, float) and np.isnan(x)) else f"{x:.{d}f}"


def compare_md(title: str, ours: dict[str, pd.Series], paper: dict[str, dict], digits=2) -> str:
    """Markdown table: rows = windows, columns = dataset (ours / paper)."""
    cols = list(ours.keys())
    head = "| Window | " + " | ".join(f"{c} ours | {c} paper" for c in cols) + " |\n"
    head += "|---|" + "---|" * (2 * len(cols)) + "\n"
    body = ""
    for h, k in WINDOWS:
        key = f"IS: {h}; OOS: {k}"
        cells = []
        for c in cols:
            o = ours[c].get(key, np.nan)
            p = paper.get(c, {}).get(key, np.nan)
            cells += [fmt(o, digits), fmt(p, digits)]
        body += f"| {key} | " + " | ".join(cells) + " |\n"
    return f"### {title}\n\n{head}{body}\n"


# ----------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", default=str(ROOT / "data" / "raw"))
    ap.add_argument("--out", default=str(ROOT / "output"))
    ap.add_argument("--end", default="2020-12", help="last month of the sample (paper: 2020-12)")
    ap.add_argument("--tables", nargs="*", default=["1", "2", "3", "4", "5", "6", "fig4", "fig5"])
    ap.add_argument("--one-sided", action="store_true", help="use t >= 3 instead of |t| >= 3")
    args = ap.parse_args()

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    sets, mkt, doc = load_all(Path(args.raw))
    kw = dict(two_sided=not args.one_sided)
    md = [f"# Replication results (sample end {args.end}, "
          f"{'one' if args.one_sided else 'two'}-sided |t|>=3)\n"]
    t0 = time.time()

    if "1" in args.tables:
        t1 = table1(sets, mkt, doc, args.end)
        t1.to_csv(out / "table1_summary.csv")
        md.append("### Table 1: summary statistics\n\n" + t1.to_markdown() + "\n\nPaper:\n\n"
                  + pd.DataFrame(pv.TABLE1).to_markdown() + "\n")
        print(t1)

    details = {}
    if "2" in args.tables:
        res = {}
        for name in ("CZ", "JKP"):
            if name in sets:
                res[name], details[name] = grid(sets[name], mkt, args.end, **kw)
                res[name].to_csv(out / f"table2_{name}.csv")
        md.append(compare_md("Table 2: average OOS Sharpe ratio (recommended weighting)",
                             {n: r["avg_oos_sr"] for n, r in res.items()}, pv.TABLE2_SR))
        md.append(compare_md("Table 2: average number of PCs used",
                             {n: r["avg_pcs"] for n, r in res.items()}, pv.TABLE2_NPC, 1))
        md.append(compare_md("Table 2: PCs as % of factors",
                             {n: 100 * r["avg_pct_pcs"] for n, r in res.items()},
                             {k: {w: 100 * v for w, v in d.items()} for k, d in pv.TABLE2_PCT.items()}, 1))
        print("Table 2 done", round(time.time() - t0), "s")

    if "3" in args.tables:
        res = {}
        for name in ("CZ_EW", "JKP_EW", "CZ_VW", "JKP_VW"):
            if name in sets:
                res[name], details[name] = grid(sets[name], mkt, args.end, **kw)
                res[name].to_csv(out / f"table3A_{name}.csv")
        if res:
            md.append(compare_md("Table 3 Panel A: OOS Sharpe, equal- vs value-weighted factors",
                                 {n: r["avg_oos_sr"] for n, r in res.items()}, pv.TABLE3A))
        print("Table 3 done", round(time.time() - t0), "s")

    if "4" in args.tables:
        res = {}
        for name in ("CZ", "JKP", "CZ_EW", "JKP_EW", "CZ_VW", "JKP_VW"):
            if name in sets:
                res[name], _ = grid(sets[name], mkt, args.end, universe="sig", **kw)
                res[name].to_csv(out / f"table4_{name}.csv")
        md.append(compare_md("Table 4: PCA on in-sample significant factors only",
                             {n: r["avg_oos_sr"] for n, r in res.items()}, pv.TABLE4))
        print("Table 4 done", round(time.time() - t0), "s")

    if "5" in args.tables:
        res = {}
        for name in ("CZ", "JKP", "CZ_EW", "JKP_EW", "CZ_VW", "JKP_VW"):
            if name in sets:
                res[name], _ = grid(sets[name], mkt, args.end, n_pcs=5, **kw)
                res[name].to_csv(out / f"table5_{name}.csv")
        md.append(compare_md("Table 5: first five PCs only",
                             {n: r["avg_oos_sr"] for n, r in res.items()}, pv.TABLE5))
        print("Table 5 done", round(time.time() - t0), "s")

    if "6" in args.tables and "CZ" in sets and doc is not None and "tstat_op" in doc.columns:
        t6 = table6(sets["CZ"], doc, args.end)
        t6.to_csv(out / "table6.csv")
        md.append("### Table 6: CZ factors with original-paper t-stat above cutoff "
                  "(direct tangency, no PCA)\n\n" + t6.to_markdown(floatfmt=".2f") + "\n")
        print("Table 6 done", round(time.time() - t0), "s")

    if "fig4" in args.tables and details:
        import figures
        figures.register(sets)
        figures.fig4(details, mkt, args.end, out, kw)
    if "fig5" in args.tables:
        import figures
        figures.fig5(sets, mkt, args.end, out, kw)

    (out / "replication_vs_paper.md").write_text("\n".join(md))
    print(f"Done in {time.time() - t0:.0f}s -> {out}")


def table6(cz: pd.DataFrame, doc: pd.DataFrame, end: str) -> pd.DataFrame:
    tst = pd.to_numeric(doc["tstat_op"], errors="coerce").reindex(cz.columns)
    send = pd.to_numeric(doc.get("sample_end"), errors="coerce").reindex(cz.columns)
    rows = {}
    for panel in ("A: full sample", "B: post-original-sample only"):
        for cut in (3, 4, 5, 6, 7, 8, 9):
            cols = tst.index[tst > cut]
            data = cz[cols].copy()
            if panel.startswith("B"):
                for c in cols:
                    if pd.notna(send[c]):
                        data.loc[: pd.Period(f"{int(send[c])}-12", "M"), c] = np.nan
            for h, k in WINDOWS:
                res = po.run_direct(data, po.Config(is_months=h, oos_months=k, end=end))
                rows[(panel, f"IS: {h}; OOS: {k}", f"t>{cut}")] = res["sr_oos"].mean()
            rows[(panel, "Max factors", f"t>{cut}")] = len(cols)
    s = pd.Series(rows)
    return s.unstack(2)


if __name__ == "__main__":
    main()
