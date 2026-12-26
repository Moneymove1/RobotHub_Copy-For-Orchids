"""Chargement de bougies OHLCV : export MT5, CSV générique, JSON freqtrade, feather/parquet."""
import json
from pathlib import Path
import numpy as np
import pandas as pd

COLS = ["open", "high", "low", "close", "volume"]


def _finish(df: pd.DataFrame) -> pd.DataFrame:
    df = df[COLS].astype(float)
    df = df[~df.index.duplicated(keep="last")].sort_index()
    df = df.dropna(subset=["open", "high", "low", "close"])
    if df.index.tz is None:
        df.index = df.index.tz_localize("UTC")
    bad = (df.high < df[["open", "close"]].max(axis=1)) | (df.low > df[["open", "close"]].min(axis=1))
    if bad.any():
        raise ValueError(f"{int(bad.sum())} bougies incohérentes (haut/bas)")
    return df


def load(path) -> pd.DataFrame:
    p = Path(path)
    suf = p.suffix.lower()
    if suf == ".json":
        rows = json.loads(p.read_text())
        df = pd.DataFrame(rows, columns=["ts"] + COLS)
        df.index = pd.to_datetime(df.pop("ts"), unit="ms", utc=True)
        return _finish(df)
    if suf in (".feather", ".parquet"):
        df = pd.read_feather(p) if suf == ".feather" else pd.read_parquet(p)
        df.columns = [c.lower() for c in df.columns]
        tcol = next(c for c in ("date", "time", "timestamp", "datetime") if c in df.columns)
        df.index = pd.to_datetime(df.pop(tcol), utc=True)
        return _finish(df)
    head = p.read_text(errors="replace")[:400]
    if "<DATE>" in head:  # export « Historique » de MetaTrader 5 (tabulations)
        df = pd.read_csv(p, sep="\t")
        df.columns = [c.strip("<>").lower() for c in df.columns]
        ts = df["date"].astype(str) + " " + (df["time"].astype(str) if "time" in df else "00:00:00")
        df.index = pd.to_datetime(ts, format="mixed", utc=True)
        df["volume"] = df["tickvol"] if "tickvol" in df else df.get("vol", 0)
        return _finish(df)
    df = pd.read_csv(p, sep=None, engine="python")
    df.columns = [str(c).strip().lower() for c in df.columns]
    ren = {"timestamp": "time", "date": "time", "datetime": "time", "timestamps": "time", "vol": "volume", "tick_volume": "volume"}
    df = df.rename(columns={k: v for k, v in ren.items() if k in df.columns and v not in df.columns})
    if "volume" not in df:
        df["volume"] = 0.0
    t = df.pop("time")
    if pd.api.types.is_numeric_dtype(t):
        unit = "ms" if float(t.iloc[0]) > 1e11 else "s"
        df.index = pd.to_datetime(t, unit=unit, utc=True)
    else:
        df.index = pd.to_datetime(t, utc=True)
    return _finish(df)


def resample(df: pd.DataFrame, rule: str) -> pd.DataFrame:
    agg = {"open": "first", "high": "max", "low": "min", "close": "last", "volume": "sum"}
    return df.resample(rule, label="left", closed="left").agg(agg).dropna(subset=["close"])


def synthetic(n: int = 20000, seed: int = 1, start: float = 3600.0, freq: str = "15min", drift: float = 0.0) -> pd.DataFrame:
    """Marche aléatoire à volatilité variable. Sert aux tests, jamais à valider une stratégie."""
    r = np.random.default_rng(seed)
    vol = np.exp(np.cumsum(r.normal(0, 0.03, n)) * 0.15 - 0.0)
    vol = 0.0012 * vol / vol.mean()
    ret = r.normal(drift, 1.0, n) * vol
    close = start * np.exp(np.cumsum(ret))
    open_ = np.r_[start, close[:-1]]
    wick = np.abs(r.normal(0, 1.0, (2, n))) * vol * close * 0.6
    high = np.maximum(open_, close) + wick[0]
    low = np.minimum(open_, close) - wick[1]
    volume = r.lognormal(5, 0.5, n) * (1 + 40 * np.abs(ret) / vol.mean() / 40)
    idx = pd.date_range("2024-01-01", periods=n, freq=freq, tz="UTC")
    return pd.DataFrame({"open": open_, "high": high, "low": low, "close": close, "volume": volume}, index=idx)
