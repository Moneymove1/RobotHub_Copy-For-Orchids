"""Indicateurs techniques. Chaque valeur à l'indice i n'utilise que les barres 0..i (aucune fuite du futur)."""
import numpy as np
import pandas as pd


def ema(s: pd.Series, n: int) -> pd.Series:
    return s.ewm(span=n, adjust=False, min_periods=n).mean()


def _wilder(s: pd.Series, n: int) -> pd.Series:
    return s.ewm(alpha=1.0 / n, adjust=False, min_periods=n).mean()


def rsi(close: pd.Series, n: int = 14) -> pd.Series:
    d = close.diff()
    up, down = d.clip(lower=0.0), (-d).clip(lower=0.0)
    rs = _wilder(up, n) / _wilder(down, n).replace(0.0, np.nan)
    out = 100.0 - 100.0 / (1.0 + rs)
    return out.where(_wilder(down, n) != 0.0, 100.0).where(_wilder(up, n).notna())


def true_range(high: pd.Series, low: pd.Series, close: pd.Series) -> pd.Series:
    pc = close.shift(1)
    return pd.concat([high - low, (high - pc).abs(), (low - pc).abs()], axis=1).max(axis=1)


def atr(high: pd.Series, low: pd.Series, close: pd.Series, n: int = 14) -> pd.Series:
    return _wilder(true_range(high, low, close), n)


def adx(high: pd.Series, low: pd.Series, close: pd.Series, n: int = 14):
    """Retourne (adx, +DI, -DI)."""
    up, dn = high.diff(), -low.diff()
    pdm = up.where((up > dn) & (up > 0), 0.0)
    mdm = dn.where((dn > up) & (dn > 0), 0.0)
    a = _wilder(true_range(high, low, close), n).replace(0.0, np.nan)
    pdi, mdi = 100.0 * _wilder(pdm, n) / a, 100.0 * _wilder(mdm, n) / a
    dx = 100.0 * (pdi - mdi).abs() / (pdi + mdi).replace(0.0, np.nan)
    return _wilder(dx, n), pdi, mdi


# ---------- indicateurs supplémentaires pour la bibliothèque de stratégies
def sma(s: pd.Series, n: int) -> pd.Series:
    return s.rolling(n).mean()


def macd(close: pd.Series, fast=12, slow=26, sig=9):
    line = close.ewm(span=fast, adjust=False).mean() - close.ewm(span=slow, adjust=False).mean()
    signal = line.ewm(span=sig, adjust=False).mean()
    return line, signal


def bbands(close: pd.Series, n=20, k=2.0):
    m, sd = close.rolling(n).mean(), close.rolling(n).std()
    return m - k * sd, m, m + k * sd


def keltner(high, low, close, n=20, m=2.0):
    mid, a = close.ewm(span=n, adjust=False).mean(), atr(high, low, close, n)
    return mid - m * a, mid, mid + m * a


def stoch(high, low, close, k=14, d=3):
    lo, hi = low.rolling(k).min(), high.rolling(k).max()
    pk = 100 * (close - lo) / (hi - lo).replace(0.0, np.nan)
    return pk, pk.rolling(d).mean()


def supertrend(high, low, close, n=10, mult=3.0) -> pd.Series:
    """Retourne la direction : +1 haussier, -1 baissier."""
    a = atr(high, low, close, n).values
    hl2 = ((high + low) / 2).values
    c = close.values
    up, dn = hl2 + mult * a, hl2 - mult * a
    out = np.zeros(len(c))
    fu, fl, d = np.nan, np.nan, 1
    for i in range(len(c)):
        if np.isnan(a[i]):
            continue
        fu = up[i] if (np.isnan(fu) or up[i] < fu or c[i - 1] > fu) else fu
        fl = dn[i] if (np.isnan(fl) or dn[i] > fl or c[i - 1] < fl) else fl
        if c[i] > fu:
            d = 1
        elif c[i] < fl:
            d = -1
        out[i] = d
    return pd.Series(out, index=close.index)


def swings(high, low, k=3):
    """Dernier sommet et dernier creux confirmés (fractale de k barres de chaque côté, connue k barres plus tard)."""
    w = 2 * k + 1
    sh = high.where(high == high.rolling(w, center=True).max()).shift(k).ffill()
    sl = low.where(low == low.rolling(w, center=True).min()).shift(k).ffill()
    return sh, sl


def session_vwap(df: pd.DataFrame) -> pd.Series:
    day = df.index.normalize()
    tp = (df.high + df.low + df.close) / 3
    v = df.volume.where(df.volume > 0, 1e-9)
    return (tp * v).groupby(day).cumsum() / v.groupby(day).cumsum()
