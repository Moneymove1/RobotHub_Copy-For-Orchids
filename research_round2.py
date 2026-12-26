"""Deuxième tour, ciblé sur ce que le premier a montré : le suivi de tendance en 1 h et 4 h.
Ajoute un filtre de tendance journalière, une référence « achats au hasard » pour séparer l'avantage de la simple hausse de l'or,
puis évalue un portefeuille des meilleures variantes choisies sur l'apprentissage seulement."""
import json, math, time
from dataclasses import replace
from multiprocessing import get_context
import numpy as np, pandas as pd
import research_sweep as rs
from tpbot import data, engine, econ, indicators as ind, strategies as st


def grid():
    g = []
    fam = [("donchian", {"n": n}) for n in (20, 40, 55, 80, 100, 150)] + [("supertrend", {"n": n, "mult": m}) for n, m in ((10, 3.0), (14, 3.0), (14, 4.0), (20, 5.0))] + \
          [("ema_cross", {"f": f, "s": s}) for f, s in ((20, 50), (50, 100), (50, 200))] + [("keltner_break", {"n": n, "m": 2.0}) for n in (20, 50)] + \
          [("roc", {"n": n, "th": th}) for n, th in ((24, 2.0), (48, 3.0))] + [("bos", {"k": k}) for k in (5, 8)] + [("macd_trend", {})] + [("tsmom", {"n": n}) for n in (50, 100, 200)] + \
          [("adx_di", {"th": 25})] + [("ema_pullback", {})]
    for name, p in fam:
        for tf in ("1h", "4h"):
            for ex in ("tendance", "large", "très large"):
                for d in ("les deux", "achat seul"):
                    for htf in (False, True):
                        g.append({"name": name, "params": p, "tf": tf, "exit": ex, "dir": d, "session": False, "htf": htf})
    for i, x in enumerate(g):
        x["id"] = i
    return g


def baseline(tf, ex, n_runs=40, per_year=45, seed=5):
    """Achats au hasard, mêmes sorties : ce que rapporte le simple fait d'être acheteur d'or."""
    df, cfg = rs.FR[tf], replace(rs.BASE, **rs.EXITS[ex])
    rng = np.random.default_rng(seed)
    k = int(per_year * 10)
    ts, rr = [], []
    for _ in range(n_runs):
        ls = np.zeros(len(df), bool)
        ls[rng.choice(np.arange(300, len(df)), k, replace=False)] = True
        tr = engine.run(df, rs.ATR[tf], ls, np.zeros(len(df), bool), cfg).trades
        ts.append(tr.entry_time.values.astype("datetime64[ns]").astype("int64")); rr.append(tr.r.values)
    return rs.seg_stats(np.concatenate(ts), np.concatenate(rr))


if __name__ == "__main__":
    t0 = time.time()
    m1 = data.load("data/XAUUSD_1m.csv")
    cal = econ.load("data/calendar/ff.csv")
    for tf in ("1h", "4h"):
        rs.FR[tf] = data.resample(m1, tf)
        rs.ATR[tf] = ind.atr(rs.FR[tf].high, rs.FR[tf].low, rs.FR[tf].close, 14).values
        rs.NEWS[tf] = econ.blackout(rs.FR[tf].index, cal, 30, 30)
    jobs = grid()
    rows, trades = [], {}
    with get_context("fork").Pool(4) as pool:
        for row, t, r in pool.imap_unordered(rs.run, jobs, chunksize=2):
            rows.append(row); trades[row["id"]] = (t, r)
        base = dict(zip([(tf, ex) for tf in ("1h", "4h") for ex in ("tendance", "large", "très large")],
                        pool.starmap(baseline, [(tf, ex) for tf in ("1h", "4h") for ex in ("tendance", "large", "très large")])))
    rows.sort(key=lambda x: x["id"])
    N = len(rows)
    for x in rows:
        b = base[(x["tf"], x["exit"])]
        x["base"] = {k: b[k]["r"] for k in ("train", "val", "test")}
        tr, va = x["train"], x["val"]
        x["selected"] = bool(tr["n"] >= 60 and tr["t"] is not None and tr["t"] >= 2.5)
        x["confirmed"] = bool(x["selected"] and va["r"] is not None and va["r"] > 0 and va["t"] >= 1.5)
    # portefeuille : les 8 meilleures variantes sur l'apprentissage (une par famille et par unité de temps au plus), risque égal
    ranked = sorted([x for x in rows if x["train"]["n"] >= 60 and x["train"]["t"] is not None], key=lambda x: -x["train"]["t"])
    picks, seen = [], set()
    for x in ranked:
        key = (x["name"], x["tf"])
        if key in seen:
            continue
        seen.add(key); picks.append(x)
        if len(picks) == 8:
            break
    t = np.concatenate([trades[x["id"]][0] for x in picks]); r = np.concatenate([trades[x["id"]][1] for x in picks]) / len(picks)
    order = np.argsort(t); t, r = t[order], r[order]
    port = {}
    for k, (a, b) in rs.SEG.items():
        m = (t >= pd.Timestamp(a, tz="UTC").value) & (t < pd.Timestamp(b, tz="UTC").value)
        x = pd.Series(r[m], pd.to_datetime(t[m], utc=True))
        monthly = x.resample("ME").sum()
        cum = x.cumsum(); dd = float((cum.cummax() - cum).max()) if len(x) else 0.0
        port[k] = {"trades": int(len(x)), "total_r": float(x.sum()), "r_par_an": float(x.sum() / ((pd.Timestamp(b) - pd.Timestamp(a)).days / 365.25)), "mois_positifs_pct": float((monthly > 0).mean() * 100),
                   "pire_mois_r": float(monthly.min()), "recul_max_r": dd, "t_mensuel": float(monthly.mean() / (monthly.std(ddof=1) / math.sqrt(len(monthly)))) if len(monthly) > 2 and monthly.std() > 0 else None}
    meta = {"essais": N, "t_hasard": math.sqrt(2 * math.log(N)), "retenues_apprentissage": sum(x["selected"] for x in rows), "confirmees_validation": sum(x["confirmed"] for x in rows),
            "attendu_par_hasard": N * 0.0062 * 0.067, "duree_s": time.time() - t0, "portefeuille": port, "portefeuille_ids": [x["id"] for x in picks],
            "base": {f"{k[0]} {k[1]}": {s: v[s]["r"] for s in ("train", "val", "test")} for k, v in base.items()}}
    json.dump({"meta": meta, "rows": rows}, open("out/sweep2.json", "w"), ensure_ascii=False)
    np.savez_compressed("out/sweep2_trades.npz", **{str(k): np.stack([v[0].astype("float64"), v[1].astype("float64")]) for k, v in trades.items()})
    f = lambda s: f"{s['n']:4d} {s['r']:+.3f} t={s['t']:+.1f}" if s["r"] is not None else "n/d"
    print(json.dumps({k: v for k, v in meta.items() if k != "portefeuille_ids"}, ensure_ascii=False, indent=1))
    for x in picks:
        print(f"{st.LABEL[x['name']][:32]:32s} {str(x['params']):22s} {x['tf']:3s} {x['exit']:10s} {x['dir']:10s} {'J' if x['htf'] else ' '} | app {f(x['train'])} | val {f(x['val'])} | test {f(x['test'])} | hasard acheteur {x['base']['train']:+.3f}/{x['base']['val']:+.3f}/{x['base']['test']:+.3f}")
