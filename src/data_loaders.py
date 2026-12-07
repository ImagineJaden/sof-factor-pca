"""
Loaders for the three public data sources used in the replication.

Every loader returns a pandas DataFrame indexed by monthly Period ('M'),
one column per factor, returns in DECIMALS (0.01 = 1%).

Sources
-------
JKP  : https://jkpfactors.com  (USA, all factors, monthly; vw_cap / ew / vw)
CZ   : https://www.openassetpricing.com  (PredictorLSretWide.csv, SignalDoc.csv,
       optional PredictorAltPorts_Deciles / DecilesVW)
FF   : Ken French data library, F-F_Research_Data_Factors (monthly)
"""
from __future__ import annotations

import io
import re
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd


# ----------------------------------------------------------------------------
# helpers
# ----------------------------------------------------------------------------
def _to_month(s: pd.Series) -> pd.PeriodIndex:
    """Parse assorted date formats (YYYY-MM-DD, YYYYMM, YYYYMMDD) to monthly periods."""
    s = s.astype(str).str.strip()
    if s.str.fullmatch(r"\d{6}").all():
        return pd.PeriodIndex(pd.to_datetime(s, format="%Y%m"), freq="M")
    if s.str.fullmatch(r"\d{8}").all():
        return pd.PeriodIndex(pd.to_datetime(s, format="%Y%m%d"), freq="M")
    return pd.PeriodIndex(pd.to_datetime(s), freq="M")


def _read_csv_maybe_zipped(path: Path) -> pd.DataFrame:
    """Read .csv, .parquet, or a .zip containing one CSV."""
    path = Path(path)
    if path.suffix.lower() == ".parquet":
        df = pd.read_parquet(path)
        if df.index.name is not None or not isinstance(df.index, pd.RangeIndex):
            df = df.reset_index()
        return df
    if path.suffix.lower() == ".zip":
        with zipfile.ZipFile(path) as zf:
            names = [n for n in zf.namelist() if n.lower().endswith(".csv")]
            if not names:
                raise ValueError(f"No CSV inside {path}")
            with zf.open(names[0]) as fh:
                return pd.read_csv(fh)
    return pd.read_csv(path)


# ----------------------------------------------------------------------------
# JKP
# ----------------------------------------------------------------------------
def load_jkp(path: str | Path) -> pd.DataFrame:
    """JKP factor returns.

    The website delivers a long file with columns
    location, name, freq, weighting, direction, n_stocks, n_stocks_min, date, ret.
    A wide file (date + one column per factor) is also accepted.
    Returns are already in decimals and already signed so that the long leg is the
    high-expected-return side ("direction" applied by JKP).
    """
    df = _read_csv_maybe_zipped(path)
    cols = {c.lower(): c for c in df.columns}
    if "name" in cols and "ret" in cols:
        df = df.rename(columns={cols["name"]: "name", cols["ret"]: "ret", cols["date"]: "date"})
        if "location" in cols:
            loc = df[cols["location"]].astype(str).str.lower()
            if (loc == "usa").any():
                df = df[loc == "usa"]
        wide = df.pivot_table(index="date", columns="name", values="ret", aggfunc="first")
    else:
        date_col = cols.get("date") or cols.get("eom") or df.columns[0]
        wide = df.set_index(date_col)
    wide.index = _to_month(pd.Series(wide.index))
    wide = wide.sort_index().astype(float)
    wide.columns.name = None
    return wide


# ----------------------------------------------------------------------------
# Chen & Zimmermann
# ----------------------------------------------------------------------------
def load_cz_wide(path: str | Path) -> pd.DataFrame:
    """CZ original-paper long-short returns (PredictorLSretWide.csv). Reported in PERCENT."""
    df = _read_csv_maybe_zipped(path)
    date_col = [c for c in df.columns if c.lower() in ("date", "yyyymm")][0]
    df.index = _to_month(df[date_col])
    df = df.drop(columns=[date_col]).sort_index().astype(float) / 100.0
    df.index.name = None
    return df


def load_cz_altports(path: str | Path) -> pd.DataFrame:
    """CZ alternative portfolios (e.g. PredictorAltPorts_Deciles[VW].csv/zip), long format.

    Keeps the long-short leg (port == 'LS'). Returns in PERCENT -> decimals.
    """
    df = _read_csv_maybe_zipped(path)
    cols = {c.lower(): c for c in df.columns}
    port = df[cols["port"]].astype(str).str.upper()
    df = df[port == "LS"]
    wide = df.pivot_table(index=cols["date"], columns=cols["signalname"], values=cols["ret"], aggfunc="first")
    wide.index = _to_month(pd.Series(wide.index))
    wide = wide.sort_index().astype(float) / 100.0
    wide.columns.name = None
    return wide


def load_cz_signaldoc(path: str | Path) -> pd.DataFrame:
    """CZ SignalDoc (.csv or .parquet), standardised to a few columns we need.

    Output columns (when available): acronym, cat_signal, predictability,
    stock_weight, ls_quantile, sample_start, sample_end, tstat_op, pub_year
    """
    raw = _read_csv_maybe_zipped(Path(path))
    norm = {re.sub(r"[^a-z0-9]", "", c.lower()): c for c in raw.columns}

    def pick(*cands):
        for c in cands:
            if c in norm:
                return norm[c]
        return None

    mapping = {
        "acronym": pick("acronym", "signalname"),
        "cat_signal": pick("catsignal"),
        "predictability": pick("predictabilityinop", "predictability"),
        "stock_weight": pick("stockweight"),
        "ls_quantile": pick("lsquantile"),
        "sample_start": pick("samplestartyear", "startyear"),
        "sample_end": pick("sampleendyear", "endyear"),
        "tstat_op": pick("tstat", "tstatop", "opt"),
        "pub_year": pick("year", "pubyear"),
    }
    out = pd.DataFrame({k: raw[v] for k, v in mapping.items() if v is not None})
    return out.set_index("acronym")


# ----------------------------------------------------------------------------
# Ken French
# ----------------------------------------------------------------------------
def load_ff_market(path: str | Path) -> pd.DataFrame:
    """Monthly Mkt-RF and RF from F-F_Research_Data_Factors(.CSV/.zip), in decimals.

    The French CSV has a text header, a monthly block (YYYYMM rows) and then an
    annual block (YYYY rows). We keep only the monthly block.
    """
    path = Path(path)
    if path.suffix.lower() == ".zip":
        with zipfile.ZipFile(path) as zf:
            name = [n for n in zf.namelist() if n.lower().endswith(".csv")][0]
            text = zf.read(name).decode("latin-1")
    else:
        text = path.read_text(encoding="latin-1")

    rows = []
    started = False
    for line in text.splitlines():
        parts = [p.strip() for p in line.split(",")]
        if parts and re.fullmatch(r"\d{6}", parts[0]):
            started = True
            rows.append(parts[:5])
        elif started and parts and re.fullmatch(r"\d{4}", parts[0] or ""):
            break  # annual block begins
    df = pd.DataFrame(rows, columns=["date", "mkt_rf", "smb", "hml", "rf"])
    df.index = _to_month(df["date"])
    df = df.drop(columns="date").astype(float) / 100.0
    df.index.name = None
    return df[["mkt_rf", "rf"]]


# ----------------------------------------------------------------------------
# file discovery: so users can drop files into data/raw with their original names
# ----------------------------------------------------------------------------
def find_file(raw_dir: str | Path, *patterns: str) -> Path | None:
    raw_dir = Path(raw_dir)
    for pat in patterns:
        hits = sorted(p for p in raw_dir.rglob("*") if p.is_file() and re.search(pat, p.name, re.I))
        if hits:
            return hits[0]
    return None


def discover(raw_dir: str | Path) -> dict[str, Path | None]:
    """Map logical dataset names to files found in raw_dir (None if absent)."""
    return {
        "jkp_vw_cap": find_file(raw_dir, r"vw_cap"),
        "jkp_ew": find_file(raw_dir, r"\[ew\]", r"_ew\b", r"jkp.*ew\.csv"),
        "jkp_vw": find_file(raw_dir, r"\[vw\]", r"_vw\.csv", r"jkp.*_vw\b"),
        "cz_op": find_file(raw_dir, r"PredictorLSretWide\.(csv|parquet|zip)$"),
        "cz_signaldoc": find_file(raw_dir, r"SignalDoc"),
        "cz_deciles_ew": find_file(raw_dir, r"AltPorts_DecilesEW\.(csv|zip|parquet)$", r"AltPorts_Deciles\.(csv|zip|parquet)$"),
        "cz_deciles_vw": find_file(raw_dir, r"AltPorts_DecilesVW\.(csv|zip|parquet)$"),
        "ff": find_file(raw_dir, r"F-F_Research_Data_Factors(_CSV)?\.(csv|zip)$", r"Research_Data_Factors"),
    }
