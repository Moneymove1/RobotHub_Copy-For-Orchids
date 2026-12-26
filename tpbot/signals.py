"""Score de confirmations (0 à 100) pour l'achat et pour la vente.

Cinq confirmations notées sur 20 : tendance, momentum, force, volume, unité de temps supérieure.
Un filtre de régime bloque les entrées quand la volatilité est dans le haut de sa distribution récente.
Tout est calculé à la clôture de la barre i ; l'ordre part à l'ouverture de la barre i+1.
"""
import numpy as np
import pandas as pd
from . import indicators as ind
from .config import Config
from .data import resample


def features(df: pd.DataFrame, cfg: Config) -> pd.DataFrame:
    c, h, l = df.close, df.high, df.low
    f = pd.DataFrame(index=df.index)
    f["ema_f"], f["ema_m"], f["ema_s"] = ind.ema(c, cfg.ema_fast), ind.ema(c, cfg.ema_mid), ind.ema(c, cfg.ema_slow)
    f["rsi"] = ind.rsi(c, cfg.rsi_n)
    f["adx"], f["pdi"], f["mdi"] = ind.adx(h, l, c, cfg.adx_n)
    f["atr"] = ind.atr(h, l, c, cfg.atr_n)
    f["vol_ratio"] = df.volume / df.volume.rolling(cfg.vol_n).mean().shift(1).replace(0.0, np.nan)
    f["vol_rank"] = (f["atr"] / c).rolling(cfg.vol_window, min_periods=cfg.vol_window // 2).rank(pct=True)

    # unité de temps supérieure : une barre n'est utilisable qu'une fois clôturée
    big = resample(df, cfg.htf)
    e = ind.ema(big.close, cfg.htf_ema)
    htf = pd.DataFrame({"above": (big.close > e).where(e.notna()).astype(float), "rising": (e > e.shift(1)).where(e.shift(1).notna()).astype(float)})
    htf.index = big.index + pd.Timedelta(cfg.htf)
    step = df.index.to_series().diff().median()
    got = htf.reindex(df.index + step, method="ffill")
    f["htf_above"], f["htf_rising"] = got["above"].values, got["rising"].values
    return f


def scores(df: pd.DataFrame, f: pd.DataFrame, cfg: Config) -> pd.DataFrame:
    c = df.close.values
    ef, em, es = f.ema_f.values, f.ema_m.values, f.ema_s.values
    with np.errstate(invalid="ignore"):
        above = (c > ef).astype(int) + (c > em) + (c > es)
        below = (c < ef).astype(int) + (c < em) + (c < es)
        rsi, adx, pdi, mdi, vr = f.rsi.values, f.adx.values, f.pdi.values, f.mdi.values, f.vol_ratio.values
        ha, hr = f.htf_above.values, f.htf_rising.values
        s = pd.DataFrame(index=df.index)
        s["trend_l"] = np.select([above == 3, above == 2, above == 1], [20, 11, 4], 0)
        s["trend_s"] = np.select([below == 3, below == 2, below == 1], [20, 11, 4], 0)
        s["mom_l"] = np.select([(rsi >= 55) & (rsi < 70), (rsi >= 70) & (rsi < 80), (rsi >= 50) & (rsi < 55)], [20, 14, 8], 0)
        s["mom_s"] = np.select([(rsi <= 45) & (rsi > 30), (rsi <= 30) & (rsi > 20), (rsi <= 50) & (rsi > 45)], [20, 14, 8], 0)
        s["str_l"] = np.select([(adx >= 25) & (pdi > mdi), (adx >= 20) & (pdi > mdi)], [20, 12], 0)
        s["str_s"] = np.select([(adx >= 25) & (mdi > pdi), (adx >= 20) & (mdi > pdi)], [20, 12], 0)
        s["vol"] = np.select([vr >= 1.5, vr >= 1.2, vr >= 1.0], [20, 12, 5], 0)
        s["htf_l"] = np.select([(ha == 1) & (hr == 1), (ha == 1) | (hr == 1)], [20, 10], 0)
        s["htf_s"] = np.select([(ha == 0) & (hr == 0), (ha == 0) | (hr == 0)], [20, 10], 0)
    s["long"] = s.trend_l + s.mom_l + s.str_l + s.vol + s.htf_l
    s["short"] = s.trend_s + s.mom_s + s.str_s + s.vol + s.htf_s
    ready = f[["ema_s", "rsi", "adx", "atr", "vol_rank", "htf_above", "htf_rising"]].notna().all(axis=1).values
    s["regime_ok"] = ready & (f.vol_rank.values <= cfg.vol_rank_max)
    s["long_sig"] = s.regime_ok & (s.long >= cfg.threshold) & (s.short <= cfg.opp_max)
    s["short_sig"] = s.regime_ok & (s.short >= cfg.threshold) & (s.long <= cfg.opp_max) & cfg.allow_short
    return s
