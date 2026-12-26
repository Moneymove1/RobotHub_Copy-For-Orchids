"""Mesure l'avantage statistique brut du signal sur tout l'historique, coupe-circuit désactivé.
Sert à répondre à une seule question : le signal gagne-t-il de l'argent, avec et sans frais ?"""
import sys, json
from dataclasses import replace
import numpy as np, pandas as pd
from tpbot import data, backtest as bt
from tpbot.config import Config

path, cfgpath, label = sys.argv[1:4]
df = data.load(path)
base = replace(Config.load(cfgpath), max_dd_pct=1000.0)
free = replace(base, commission_bps=0, spread=0, spread_bps=0, slippage=0, slippage_bps=0, swap_long=0, swap_short=0)
out = {}
for name, cfg in (("avec frais", base), ("sans aucun frais", free)):
    res, f, s = bt.backtest(df, cfg)
    m = bt.metrics(res, cfg)
    tr = res.trades
    by_year = tr.groupby(tr.entry_time.dt.year).r.agg(["count", "mean"]).round(3)
    print(f"--- {label}, {name} : {m['trades']} trades | gain moyen {m['avg_r']:.3f} R (IC 95 % {m['avg_r_ci95'][0]:.3f} à {m['avg_r_ci95'][1]:.3f}) | réussite {m['win_rate']:.1f} % | facteur de profit {m['profit_factor']:.2f} | net {m['net_pct']:.1f} % | recul max {m['max_dd_pct']:.1f} % | Sharpe {m['sharpe']:.2f} | long {m['long_trades']}")
    print("    par année (trades, R moyen):", {int(k): (int(v['count']), float(v['mean'])) for k, v in by_year.iterrows()})
    for side in ("long", "short"):
        x = tr[tr.side == side].r
        print(f"    {side}: {len(x)} trades, R moyen {x.mean():.3f}")
    out[name] = m
    if name == "avec frais":
        b = bt.random_baseline(df, f, cfg, m["trades"], m["long_trades"] / m["trades"], runs=60)
        pct = float((b["_avg_rs"] < m["avg_r"]).mean() * 100)
        print(f"    hasard (60 tirages, ~{b['avg_trades']:.0f} trades): R moyen médian {b['avg_r_median']:.3f} ; la stratégie bat {pct:.0f} % des tirages")
print("    acheter et garder:", round(bt.buy_and_hold(df), 1), "%")
