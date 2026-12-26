"""Bibliothèque de stratégies. Chaque fonction reçoit des bougies et retourne (achat, vente) : deux séries booléennes
décidées à la clôture de la barre. Aucune n'utilise d'information future ; un test le vérifie pour toutes.
"""
import numpy as np
import pandas as pd
from . import indicators as ind


def _cross_up(a, b):
    return (a > b) & (a.shift(1) <= b.shift(1))


def _first_per_day(sig: pd.Series) -> pd.Series:
    return sig & (sig.groupby(sig.index.normalize()).cumsum() == 1)


def _trend(df, n=200):
    e = ind.ema(df.close, n)
    return df.close > e, df.close < e


# ---------- suivi de tendance et cassures
def donchian(df, n=20):
    return df.close > df.high.rolling(n).max().shift(1), df.close < df.low.rolling(n).min().shift(1)


def ema_cross(df, f=20, s=50):
    a, b = ind.ema(df.close, f), ind.ema(df.close, s)
    return _cross_up(a, b), _cross_up(b, a)


def ema_pullback(df, f=20, s=50, t=200):
    ef, es, et = ind.ema(df.close, f), ind.ema(df.close, s), ind.ema(df.close, t)
    up, dn = (ef > es) & (es > et), (ef < es) & (es < et)
    return up & (df.low <= ef) & (df.close > ef) & (df.close > df.open), dn & (df.high >= ef) & (df.close < ef) & (df.close < df.open)


def supertrend(df, n=10, mult=3.0):
    d = ind.supertrend(df.high, df.low, df.close, n, mult)
    return (d == 1) & (d.shift(1) == -1), (d == -1) & (d.shift(1) == 1)


def macd_trend(df, t=200):
    line, sig = ind.macd(df.close)
    up, dn = _trend(df, t)
    return _cross_up(line, sig) & up, _cross_up(sig, line) & dn


def adx_di(df, th=20):
    a, p, m = ind.adx(df.high, df.low, df.close)
    return _cross_up(p, m) & (a > th), _cross_up(m, p) & (a > th)


def bb_squeeze(df, n=20, k=2.0):
    lo, mid, hi = ind.bbands(df.close, n, k)
    bw = (hi - lo) / mid
    tight = bw.shift(1).rolling(100).rank(pct=True) < 0.3
    return tight & (df.close > hi), tight & (df.close < lo)


def keltner_break(df, n=20, m=2.0):
    lo, _, hi = ind.keltner(df.high, df.low, df.close, n, m)
    return _cross_up(df.close, hi), _cross_up(lo, df.close)


def bos(df, k=3):
    sh, sl = ind.swings(df.high, df.low, k)
    return _cross_up(df.close, sh), _cross_up(sl, df.close)


def momentum_burst(df, k=2.0):
    a = ind.atr(df.high, df.low, df.close).shift(1)
    rng = df.high - df.low
    big = rng > k * a
    return big & (df.close > df.high - 0.25 * rng), big & (df.close < df.low + 0.25 * rng)


def nr7(df):
    rng = df.high - df.low
    narrow = (rng == rng.rolling(7).min()).shift(1).fillna(False)
    return narrow & (df.close > df.high.shift(1)), narrow & (df.close < df.low.shift(1))


def inside_bar(df):
    inside = ((df.high < df.high.shift(1)) & (df.low > df.low.shift(1))).shift(1).fillna(False)
    return inside & (df.close > df.high.shift(2)), inside & (df.close < df.low.shift(2))


def roc(df, n=12, th=1.5):
    a = ind.atr(df.high, df.low, df.close)
    mv = (df.close - df.close.shift(n)) / a
    return _cross_up(mv, pd.Series(th, df.index)), _cross_up(pd.Series(-th, df.index), mv)


def tsmom(df, n=100):
    """Momentum de série temporelle : le prix repasse au-dessus de son niveau d'il y a n barres."""
    ref = df.close.shift(n)
    return _cross_up(df.close, ref), _cross_up(ref, df.close)


def htf_filter(df, rule="1D", n=50):
    """Tendance de fond sur une unité de temps supérieure, connue seulement une fois sa barre clôturée."""
    big = df.close.resample(rule, label="left", closed="left").last().dropna()
    e = ind.ema(big, n)
    up = ((big > e) & (e > e.shift(1))).astype(float).where(e.shift(1).notna())
    dn = ((big < e) & (e < e.shift(1))).astype(float).where(e.shift(1).notna())
    avail = big.index + pd.Timedelta(rule)
    step = df.index.to_series().diff().median()
    u = pd.Series(up.values, avail).reindex(df.index + step, method="ffill").values
    d = pd.Series(dn.values, avail).reindex(df.index + step, method="ffill").values
    return u == 1, d == 1


# ---------- retour à la moyenne
def rsi_pullback(df, n=3, lo=15, t=200):
    r = ind.rsi(df.close, n)
    up, dn = _trend(df, t)
    return up & (r < lo), dn & (r > 100 - lo)


def bb_fade(df, n=20, k=2.0, adx_max=25):
    lo, _, hi = ind.bbands(df.close, n, k)
    a = ind.adx(df.high, df.low, df.close)[0]
    return (df.close < lo) & (a < adx_max), (df.close > hi) & (a < adx_max)


def stoch_cross(df, k=14, os=20):
    pk, pd_ = ind.stoch(df.high, df.low, df.close, k)
    up, dn = _trend(df)
    return _cross_up(pk, pd_) & (pk < os) & up, _cross_up(pd_, pk) & (pk > 100 - os) & dn


def sweep_reversal(df, n=20):
    pl, ph = df.low.rolling(n).min().shift(1), df.high.rolling(n).max().shift(1)
    return (df.low < pl) & (df.close > pl), (df.high > ph) & (df.close < ph)


def engulfing(df):
    po, pc = df.open.shift(1), df.close.shift(1)
    r = ind.rsi(df.close, 14)
    up, dn = _trend(df)
    bull = (pc < po) & (df.close > df.open) & (df.close > po) & (df.open <= pc)
    bear = (pc > po) & (df.close < df.open) & (df.close < po) & (df.open >= pc)
    return bull & up & (r.shift(1) < 50), bear & dn & (r.shift(1) > 50)


def pinbar(df, n=10):
    rng = (df.high - df.low).replace(0.0, np.nan)
    body_hi, body_lo = df[["open", "close"]].max(axis=1), df[["open", "close"]].min(axis=1)
    return ((body_lo - df.low) / rng > 0.6) & (df.low <= df.low.rolling(n).min()), ((df.high - body_hi) / rng > 0.6) & (df.high >= df.high.rolling(n).max())


def vwap_fade(df, k=2.0):
    v, a = ind.session_vwap(df), ind.atr(df.high, df.low, df.close)
    return df.close < v - k * a, df.close > v + k * a


def vwap_trend(df):
    v = ind.session_vwap(df)
    up, dn = _trend(df)
    return _cross_up(df.close, v) & up, _cross_up(v, df.close) & dn


# ---------- séances et heures
def orb(df, hour=7, minute=0, range_min=30, window_h=3):
    m = df.index.hour * 60 + df.index.minute
    s = hour * 60 + minute
    in_rng = (m >= s) & (m < s + range_min)
    day = df.index.normalize()
    hi = df.high.where(in_rng).groupby(day).transform("max")
    lo = df.low.where(in_rng).groupby(day).transform("min")
    win = (m >= s + range_min) & (m < s + range_min + window_h * 60)
    return _first_per_day(pd.Series(win, df.index) & (df.close > hi)), _first_per_day(pd.Series(win, df.index) & (df.close < lo))


def asian_breakout(df):
    return orb(df, hour=0, minute=0, range_min=420, window_h=4)


def hour_drift(df, hour=13, side=1):
    at = pd.Series((df.index.hour == hour) & (df.index.minute == 0), df.index)
    none = pd.Series(False, df.index)
    return (at, none) if side == 1 else (none, at)


def score5(df, threshold=70):
    from dataclasses import replace
    from . import signals
    from .config import Config
    cfg = replace(Config(), threshold=threshold)
    s = signals.scores(df, signals.features(df, cfg), cfg)
    return s.long_sig, s.short_sig


REGISTRY = {f.__name__: f for f in (tsmom, donchian, ema_cross, ema_pullback, supertrend, macd_trend, adx_di, bb_squeeze, keltner_break, bos, momentum_burst, nr7, inside_bar, roc,
                                    rsi_pullback, bb_fade, stoch_cross, sweep_reversal, engulfing, pinbar, vwap_fade, vwap_trend, orb, asian_breakout, hour_drift, score5)}
LABEL = {
    "tsmom": "Momentum de série temporelle",
    "donchian": "Cassure de plus haut / plus bas", "ema_cross": "Croisement de moyennes", "ema_pullback": "Repli sur la moyenne en tendance", "supertrend": "Supertrend",
    "macd_trend": "MACD dans la tendance", "adx_di": "Croisement DI avec ADX", "bb_squeeze": "Sortie de compression (Bollinger)", "keltner_break": "Cassure de canal de Keltner",
    "bos": "Cassure de structure (BOS)", "momentum_burst": "Bougie d'impulsion", "nr7": "Cassure après range étroit (NR7)", "inside_bar": "Cassure d'inside bar", "roc": "Accélération (ROC)",
    "rsi_pullback": "Repli RSI court dans la tendance", "bb_fade": "Retour à la moyenne (Bollinger)", "stoch_cross": "Stochastique en zone extrême", "sweep_reversal": "Prise de liquidité puis retournement",
    "engulfing": "Englobante dans la tendance", "pinbar": "Pin bar sur extrême", "vwap_fade": "Écart au VWAP", "vwap_trend": "Reprise du VWAP dans la tendance",
    "orb": "Cassure du range d'ouverture", "asian_breakout": "Cassure du range asiatique", "hour_drift": "Effet d'heure", "score5": "Score à 5 confirmations",
}
