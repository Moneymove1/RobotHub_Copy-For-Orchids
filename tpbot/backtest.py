"""Backtest, mesures, comparaison au hasard, robustesse des paramètres et critères de passage au réel."""
from dataclasses import replace
import numpy as np
import pandas as pd
from .config import Config
from . import engine, signals


def backtest(df: pd.DataFrame, cfg: Config, blackout=None):
    f = signals.features(df, cfg)
    s = signals.scores(df, f, cfg)
    res = engine.run(df, f.atr.values, s.long_sig.values, s.short_sig.values, cfg, blackout)
    return res, f, s


def metrics(res: engine.Result, cfg: Config, seed: int = 7) -> dict:
    tr, eq = res.trades, res.equity
    n = len(tr)
    out = {"trades": n, "killed_at": str(res.killed_at) if res.killed_at is not None else None}
    start, end = cfg.start_equity, float(eq.iloc[-1])
    out["net_pct"] = (end / start - 1) * 100
    roll = eq.cummax()
    out["max_dd_pct"] = float(((roll - eq) / roll).max() * 100)
    daily = eq.resample("1D").last().dropna().pct_change().dropna()
    out["sharpe"] = float(daily.mean() / daily.std() * np.sqrt(cfg.periods_per_year)) if len(daily) > 2 and daily.std() > 0 else None
    span_days = max((eq.index[-1] - eq.index[0]).days, 1)
    out["years"] = span_days / 365.25
    out["trades_per_week"] = n / (span_days / 7)
    if n == 0:
        return out
    r = tr.r.values
    wins, losses = tr.pnl[tr.pnl > 0], tr.pnl[tr.pnl <= 0]
    out["win_rate"] = len(wins) / n * 100
    out["avg_r"] = float(r.mean())
    out["profit_factor"] = float(wins.sum() / -losses.sum()) if losses.sum() < 0 else None
    out["avg_win"], out["avg_loss"] = float(wins.mean()) if len(wins) else 0.0, float(losses.mean()) if len(losses) else 0.0
    out["avg_bars"] = float(tr.bars.mean())
    streak = best = 0
    for x in r:
        streak = streak + 1 if x <= 0 else 0
        best = max(best, streak)
    out["max_losing_streak"] = best
    rng = np.random.default_rng(seed)
    boot = rng.choice(r, size=(4000, n), replace=True).mean(axis=1)
    out["avg_r_ci95"] = [float(np.percentile(boot, 2.5)), float(np.percentile(boot, 97.5))]
    out["p_avg_r_le_0"] = float((boot <= 0).mean())
    out["long_trades"] = int((tr.side == "long").sum())
    out["by_reason"] = tr.groupby("reason").pnl.agg(["count", "sum"]).round(2).to_dict("index")
    return out


def random_baseline(df: pd.DataFrame, f: pd.DataFrame, cfg: Config, n_trades: int, long_share: float, runs: int = 200, seed: int = 11) -> dict:
    """Entrées au hasard, mêmes stops, mêmes cibles, même gestion du risque. Mesure ce que les confirmations ajoutent."""
    rng = np.random.default_rng(seed)
    n = len(df)
    valid = np.flatnonzero(f.atr.notna().values & f.ema_s.notna().values)
    nets, avg_rs, counts = [], [], []
    for _ in range(runs):
        k = min(len(valid), int(n_trades * 1.15) + 1)
        pick = rng.choice(valid, size=k, replace=False)
        is_long = rng.random(k) < long_share
        ls, ss = np.zeros(n, bool), np.zeros(n, bool)
        ls[pick[is_long]] = True
        ss[pick[~is_long]] = True
        r = engine.run(df, f.atr.values, ls, ss, cfg)
        nets.append((r.equity.iloc[-1] / cfg.start_equity - 1) * 100)
        avg_rs.append(r.trades.r.mean() if len(r.trades) else 0.0)
        counts.append(len(r.trades))
    nets, avg_rs = np.array(nets), np.array(avg_rs)
    return {"runs": runs, "avg_trades": float(np.mean(counts)), "net_pct_median": float(np.median(nets)),
            "net_pct_p5": float(np.percentile(nets, 5)), "net_pct_p95": float(np.percentile(nets, 95)),
            "avg_r_median": float(np.median(avg_rs)), "avg_r_p95": float(np.percentile(avg_rs, 95)),
            "_nets": nets, "_avg_rs": avg_rs}


def robustness(df: pd.DataFrame, cfg: Config) -> pd.DataFrame:
    """Le résultat tient-il quand on bouge les réglages ? Une stratégie qui ne gagne que sur une case est suspecte."""
    rows = []
    for thr in (60, 70, 80):
        for stop in (1.0, 1.5, 2.0):
            for t2 in (1.5, 2.0, 3.0):
                c = replace(cfg, threshold=thr, atr_stop=stop, t2_r=t2)
                res, _, _ = backtest(df, c)
                m = metrics(res, c)
                rows.append({"seuil": thr, "stop_atr": stop, "cible2_r": t2, "trades": m["trades"], "net_pct": round(m["net_pct"], 1),
                             "avg_r": round(m.get("avg_r", 0.0), 3), "max_dd_pct": round(m["max_dd_pct"], 1)})
    return pd.DataFrame(rows)


def buy_and_hold(df: pd.DataFrame) -> float:
    return float(df.close.iloc[-1] / df.close.iloc[0] - 1) * 100


# Critères de passage au capital réel. Ce sont des garde-fous proposés, à valider par le propriétaire du compte.
GATE = {"min_trades": 200, "min_profit_factor": 1.3, "max_dd_pct": 15.0, "max_p_avg_r_le_0": 0.05, "min_random_percentile": 95.0, "min_profitable_cells_pct": 70.0}


def gate(m: dict, base: dict, rob: pd.DataFrame) -> list:
    pct = float((base["_avg_rs"] < m.get("avg_r", -9)).mean() * 100) if m["trades"] else 0.0
    cells = float((rob.net_pct > 0).mean() * 100)
    pf = m.get("profit_factor") or 0.0
    return [
        ("Nombre de trades suffisant", m["trades"] >= GATE["min_trades"], f"{m['trades']} (minimum {GATE['min_trades']})"),
        ("Facteur de profit", pf >= GATE["min_profit_factor"], f"{pf:.2f} (minimum {GATE['min_profit_factor']})"),
        ("Recul maximal", m["max_dd_pct"] <= GATE["max_dd_pct"] and m["killed_at"] is None, f"{m['max_dd_pct']:.1f} % (maximum {GATE['max_dd_pct']} %)"),
        ("Gain moyen positif, hors hasard d'échantillon", m.get("p_avg_r_le_0", 1.0) <= GATE["max_p_avg_r_le_0"], f"probabilité que le gain moyen réel soit nul ou négatif : {m.get('p_avg_r_le_0', 1.0) * 100:.0f} %"),
        ("Meilleur que des entrées au hasard", pct >= GATE["min_random_percentile"], f"bat {pct:.0f} % des tirages au hasard (minimum {GATE['min_random_percentile']:.0f} %)"),
        ("Robuste aux réglages", cells >= GATE["min_profitable_cells_pct"], f"{cells:.0f} % des 27 réglages voisins sont gagnants (minimum {GATE['min_profitable_cells_pct']:.0f} %)"),
    ]
