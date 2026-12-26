"""Balayage à grande échelle : des centaines de variantes de stratégies sur 10 ans de XAUUSD réel, frais inclus.

Protocole (fixé avant de regarder les résultats) :
  - apprentissage 2017-2021, validation 2022-2024, test final 2025-2026 ;
  - taille fixe (0,1 % d'un capital très grand) pour que chaque trade pèse pareil, quelle que soit l'année ;
  - une variante est « retenue » si : au moins 80 trades en apprentissage, t >= 2,5 en apprentissage,
    puis gain moyen positif et t >= 1,5 en validation. Le test final ne sert qu'à vérifier, jamais à choisir ;
  - le nombre d'essais est compté : avec N essais, le meilleur t attendu par pur hasard vaut environ racine(2 ln N).
"""
import json
import math
import sys
import time
from dataclasses import replace
from multiprocessing import get_context
import numpy as np
import pandas as pd
from tpbot import data, engine, econ, indicators as ind, strategies as st
from tpbot.config import Config

BASE = replace(Config.load("config/xauusd_cfd.toml"), start_equity=1e7, risk_pct=0.1, size_step=1e-4, min_size=1e-4, max_dd_pct=1000.0, daily_loss_pct=0.3, max_trades_day=6, cooldown_bars=2)
EXITS = {"très large": dict(atr_stop=4.0, t1_r=3.0, t2_r=10.0, max_bars=900), "serré": dict(atr_stop=1.0, t1_r=1.0, t2_r=1.5, max_bars=24), "équilibré": dict(atr_stop=1.5, t1_r=1.0, t2_r=2.0, max_bars=96),
         "tendance": dict(atr_stop=2.0, t1_r=1.5, t2_r=4.0, max_bars=240), "large": dict(atr_stop=3.0, t1_r=2.0, t2_r=6.0, max_bars=480)}
SEG = {"train": ("2017-01-01", "2022-01-01"), "val": ("2022-01-01", "2025-01-01"), "test": ("2025-01-01", "2027-01-01")}
FR, ATR, NEWS = {}, {}, {}


def grid():
    g = []
    def add(name, params, tfs, exits, dirs=("les deux",), sessions=(False,)):
        for tf in tfs:
            for ex in exits:
                for d in dirs:
                    for ses in sessions:
                        g.append({"name": name, "params": params, "tf": tf, "exit": ex, "dir": d, "session": ses})
    T, TX, TD = ("15min", "1h", "4h"), ("équilibré", "tendance", "large"), ("les deux", "achat seul")
    for n in (20, 55, 100): add("donchian", {"n": n}, T, TX, TD)
    for f, s in ((10, 30), (20, 50), (50, 200)): add("ema_cross", {"f": f, "s": s}, T, TX, TD)
    for p in ({}, {"f": 10, "s": 20, "t": 100}): add("ema_pullback", p, T, TX, TD)
    for n, m in ((10, 3.0), (10, 2.0), (14, 4.0)): add("supertrend", {"n": n, "mult": m}, T, TX, TD)
    add("macd_trend", {}, T, TX, TD)
    for th in (20, 25): add("adx_di", {"th": th}, T, TX, TD)
    add("bb_squeeze", {}, T, TX, TD)
    for m in (2.0, 1.5): add("keltner_break", {"m": m}, T, TX, TD)
    for k in (3, 5): add("bos", {"k": k}, T, TX, TD)
    for n, th in ((12, 1.5), (24, 2.0)): add("roc", {"n": n, "th": th}, T, TX, TD)
    I, BX, RX, S2 = ("5min", "15min", "1h"), ("serré", "équilibré", "tendance"), ("serré", "équilibré"), (False, True)
    for k in (2.0, 3.0): add("momentum_burst", {"k": k}, I, BX, sessions=S2)
    add("nr7", {}, I, BX, sessions=S2); add("inside_bar", {}, I, BX, sessions=S2)
    for n, lo in ((3, 15), (2, 10), (5, 25)): add("rsi_pullback", {"n": n, "lo": lo}, I, RX, sessions=S2)
    for k, a in ((2.0, 25), (2.5, 30)): add("bb_fade", {"k": k, "adx_max": a}, I, RX, sessions=S2)
    add("stoch_cross", {}, I, RX, sessions=S2)
    for n in (20, 50): add("sweep_reversal", {"n": n}, I, RX, sessions=S2)
    add("engulfing", {}, I, RX, sessions=S2); add("pinbar", {}, I, RX, sessions=S2)
    for k in (2.0, 3.0): add("vwap_fade", {"k": k}, I, RX, sessions=S2)
    add("vwap_trend", {}, I, RX, sessions=S2)
    for h, mi, r in ((7, 0, 30), (7, 0, 60), (13, 30, 30), (13, 30, 60)): add("orb", {"hour": h, "minute": mi, "range_min": r}, ("5min", "15min"), ("équilibré", "tendance"))
    add("asian_breakout", {}, ("5min", "15min"), ("équilibré", "tendance"))
    for h in range(24):
        for side in (1, -1): add("hour_drift", {"hour": h, "side": side}, ("1h",), ("équilibré",))
    for th in (60, 70, 80): add("score5", {"threshold": th}, T, ("équilibré", "tendance"))
    for name, p in (("momentum_burst", {"k": 2.0}), ("rsi_pullback", {"n": 3, "lo": 15}), ("bb_fade", {}), ("sweep_reversal", {"n": 20}), ("vwap_fade", {"k": 2.0}),
                    ("donchian", {"n": 20}), ("supertrend", {}), ("orb", {"hour": 13, "minute": 30, "range_min": 15}), ("ema_pullback", {})):
        add(name, p, ("1min",), ("serré", "équilibré"))
    for i, x in enumerate(g):
        x["id"] = i
    return g


def seg_stats(t, r):
    out = {}
    for k, (a, b) in SEG.items():
        m = (t >= pd.Timestamp(a, tz="UTC").value) & (t < pd.Timestamp(b, tz="UTC").value)
        x = r[m]
        n = len(x)
        if n < 2:
            out[k] = {"n": int(n), "r": None, "t": None, "pf": None}
            continue
        sd = x.std(ddof=1)
        wins, losses = x[x > 0].sum(), -x[x <= 0].sum()
        out[k] = {"n": int(n), "r": float(x.mean()), "t": float(x.mean() / (sd / math.sqrt(n))) if sd > 0 else 0.0, "pf": float(wins / losses) if losses > 0 else None, "sum_r": float(x.sum())}
    return out


def run(job):
    df, cfg = FR[job["tf"]], replace(BASE, **EXITS[job["exit"]])
    ls, ss = st.REGISTRY[job["name"]](df, **job["params"])
    ls, ss = np.asarray(ls.fillna(False), bool), np.asarray(ss.fillna(False), bool)
    if job["dir"] == "achat seul":
        ss = np.zeros(len(df), bool)
    if job["session"]:
        ok = (df.index.hour >= 7) & (df.index.hour < 21)
        ls, ss = ls & ok, ss & ok
    if job.get("htf"):
        up, dn = st.htf_filter(df)
        ls, ss = ls & up, ss & dn
    res = engine.run(df, ATR[job["tf"]], ls, ss, cfg)
    tr = res.trades
    t = tr.entry_time.values.astype("datetime64[ns]").astype("int64") if len(tr) else np.zeros(0, "int64")
    r = tr.r.values.astype("float64") if len(tr) else np.zeros(0)
    news = NEWS[job["tf"]]
    pos = np.searchsorted(df.index.values.astype("datetime64[ns]").astype("int64"), t)
    innews = news[np.minimum(pos, len(news) - 1)] if len(t) else np.zeros(0, bool)
    row = dict(job)
    row.update(seg_stats(t, r))
    row["all"] = {"n": int(len(r)), "r": float(r.mean()) if len(r) else None, "long_share": float((tr.side == "long").mean()) if len(tr) else None}
    row["news"] = {"n_in": int(innews.sum()), "r_in": float(r[innews].mean()) if innews.any() else None, "n_out": int((~innews).sum()), "r_out": float(r[~innews].mean()) if (~innews).any() else None}
    return row, t.astype("int64"), r.astype("float32")


if __name__ == "__main__":
    t0 = time.time()
    m1 = data.load("data/XAUUSD_1m.csv")
    cal = econ.load("data/calendar/ff.csv")
    for tf in ("1min", "5min", "15min", "1h", "4h"):
        FR[tf] = m1 if tf == "1min" else data.resample(m1, tf)
        ATR[tf] = ind.atr(FR[tf].high, FR[tf].low, FR[tf].close, 14).values
        NEWS[tf] = econ.blackout(FR[tf].index, cal, 30, 30)
    jobs = grid()
    if len(sys.argv) > 1:
        jobs = jobs[::int(sys.argv[1])]
    print(f"{len(jobs)} essais, données prêtes en {time.time() - t0:.0f} s", flush=True)
    jobs.sort(key=lambda j: {"1min": 0, "5min": 1, "15min": 2, "1h": 3, "4h": 4}[j["tf"]])
    rows, trades = [], {}
    with get_context("fork").Pool(4) as pool:
        for k, (row, t, r) in enumerate(pool.imap_unordered(run, jobs, chunksize=1)):
            rows.append(row)
            trades[str(row["id"])] = np.stack([t.astype("float64"), r.astype("float64")]) if len(t) else np.zeros((2, 0))
            if (k + 1) % 40 == 0:
                print(f"{k + 1}/{len(jobs)}  ({time.time() - t0:.0f} s)", flush=True)
    rows.sort(key=lambda x: x["id"])
    N = len(rows)
    for x in rows:
        tr, va = x["train"], x["val"]
        x["selected"] = bool(tr["n"] >= 80 and tr["t"] is not None and tr["t"] >= 2.5)
        x["confirmed"] = bool(x["selected"] and va["r"] is not None and va["r"] > 0 and va["t"] >= 1.5)
    meta = {"essais": N, "t_hasard": math.sqrt(2 * math.log(N)), "retenues_apprentissage": sum(x["selected"] for x in rows), "confirmees_validation": sum(x["confirmed"] for x in rows),
            "attendu_par_hasard": N * 0.0062 * 0.067, "segments": SEG, "duree_s": time.time() - t0}
    json.dump({"meta": meta, "rows": rows}, open("out/sweep.json", "w"), ensure_ascii=False)
    np.savez_compressed("out/sweep_trades.npz", **trades)
    print(json.dumps(meta, ensure_ascii=False, indent=1))
