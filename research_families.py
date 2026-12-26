"""Compare plusieurs familles de stratégies sur le vrai XAUUSD, frais inclus.

Protocole :
  - développement 2017-2022, validation 2023-2026 ;
  - taille fixe à 0,1 % d'un capital très grand, pour que tous les trades de toutes les années comptent pareil ;
  - une famille n'est « candidate » que si son gain moyen en développement est positif avec un intervalle à 95 % au-dessus de zéro ;
  - le nombre total d'essais est affiché : plus il y a d'essais, plus un bon résultat isolé peut venir du hasard.
"""
import json
from dataclasses import replace
import numpy as np
import pandas as pd
from tpbot import data, engine, signals, indicators as ind
from tpbot.config import Config
from tpbot.backtest import metrics

BASE = replace(Config.load("config/xauusd_cfd.toml"), start_equity=1e7, risk_pct=0.1, size_step=1e-4, min_size=1e-4, max_dd_pct=1000.0, daily_loss_pct=0.3, max_trades_day=6)
SPLIT = pd.Timestamp("2023-01-01", tz="UTC")
m1 = data.load("data/XAUUSD_1m.csv")


def donchian(df, n):
    return df.close > df.high.rolling(n).max().shift(1), df.close < df.low.rolling(n).min().shift(1)


def pullback(df, lo=15):
    e, r = ind.ema(df.close, 200), ind.rsi(df.close, 3)
    return (df.close > e) & (r < lo), (df.close < e) & (r > 100 - lo)


def meanrev(df, z=2.0):
    m, sd = df.close.rolling(20).mean(), df.close.rolling(20).std()
    zs, a = (df.close - m) / sd, ind.adx(df.high, df.low, df.close)[0]
    return (zs < -z) & (a < 20), (zs > z) & (a < 20)


def ma_cross(df, f=50, s=200):
    a, b = ind.ema(df.close, f), ind.ema(df.close, s)
    return (a > b) & (a.shift(1) <= b.shift(1)), (a < b) & (a.shift(1) >= b.shift(1))


def asian_breakout(df):
    day = df.index.normalize()
    asia = df[df.index.hour < 7]
    hi, lo = asia.high.groupby(asia.index.normalize()).max().reindex(day).values, asia.low.groupby(asia.index.normalize()).min().reindex(day).values
    win = (df.index.hour >= 7) & (df.index.hour < 11)
    return pd.Series(win & (df.close.values > hi), df.index), pd.Series(win & (df.close.values < lo), df.index)


def score(df, cfg):
    s = signals.scores(df, signals.features(df, cfg), cfg)
    return s.long_sig, s.short_sig


TREND = dict(atr_stop=2.0, t1_r=1.5, t2_r=4.0, max_bars=240)
REVERT = dict(atr_stop=1.5, t1_r=1.0, t2_r=1.5, max_bars=48)
TRIALS = [
    ("Score à 5 confirmations", "15min", lambda d, c: score(d, c), {}),
    ("Score à 5 confirmations", "1h", lambda d, c: score(d, c), {}),
    ("Score à 5 confirmations", "4h", lambda d, c: score(d, replace(c, htf="1D")), {}),
    ("Cassure de plus haut 20 barres", "1h", lambda d, c: donchian(d, 20), TREND),
    ("Cassure de plus haut 55 barres", "1h", lambda d, c: donchian(d, 55), TREND),
    ("Cassure de plus haut 20 barres", "4h", lambda d, c: donchian(d, 20), TREND),
    ("Cassure de plus haut 55 barres", "4h", lambda d, c: donchian(d, 55), TREND),
    ("Croisement de moyennes 50/200", "1h", lambda d, c: ma_cross(d), TREND),
    ("Croisement de moyennes 50/200", "4h", lambda d, c: ma_cross(d), TREND),
    ("Repli dans la tendance (RSI 3)", "15min", lambda d, c: pullback(d), REVERT),
    ("Repli dans la tendance (RSI 3)", "1h", lambda d, c: pullback(d), REVERT),
    ("Repli dans la tendance (RSI 3)", "4h", lambda d, c: pullback(d), REVERT),
    ("Retour à la moyenne en range", "15min", lambda d, c: meanrev(d), REVERT),
    ("Retour à la moyenne en range", "1h", lambda d, c: meanrev(d), REVERT),
    ("Cassure du range asiatique", "15min", lambda d, c: asian_breakout(d), dict(atr_stop=2.0, t1_r=1.0, t2_r=2.5, max_bars=40)),
]
frames, rows = {}, []
for name, tf, fn, over in TRIALS:
    if tf not in frames:
        frames[tf] = data.resample(m1, tf)
    df, cfg = frames[tf], replace(BASE, **over)
    ls, ss = fn(df, cfg)
    atr = ind.atr(df.high, df.low, df.close, cfg.atr_n).values
    ls, ss = np.asarray(ls.fillna(False) if hasattr(ls, "fillna") else ls, bool), np.asarray(ss.fillna(False) if hasattr(ss, "fillna") else ss, bool)
    row = {"famille": name, "tf": tf}
    for seg, mask in (("dev", df.index < SPLIT), ("val", df.index >= SPLIT)):
        part = df[mask]
        res = engine.run(part, atr[mask], ls[mask], ss[mask], cfg)
        m = metrics(res, cfg)
        lo, hi = m.get("avg_r_ci95", [None, None])
        row.update({f"{seg}_n": m["trades"], f"{seg}_r": m.get("avg_r"), f"{seg}_lo": lo, f"{seg}_hi": hi, f"{seg}_pf": m.get("profit_factor")})
    row["candidate"] = bool(row["dev_lo"] is not None and row["dev_lo"] > 0)
    rows.append(row)
    f = lambda x: "  n/d " if x is None else f"{x:+.3f}"
    print(f"{name:34s} {tf:6s} | dév {row['dev_n']:5d} trades {f(row['dev_r'])} R [{f(row['dev_lo'])}, {f(row['dev_hi'])}] | val {row['val_n']:5d} trades {f(row['val_r'])} R [{f(row['val_lo'])}, {f(row['val_hi'])}] {'<- candidate' if row['candidate'] else ''}", flush=True)
json.dump({"essais": len(rows), "resultats": rows}, open("out/familles.json", "w"), indent=1, ensure_ascii=False)
print(f"\n{len(rows)} essais. Avec autant d'essais, un seuil honnête par essai est p < {0.05 / len(rows):.4f}, pas 0,05.")
