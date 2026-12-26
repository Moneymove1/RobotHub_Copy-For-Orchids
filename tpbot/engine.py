"""Moteur d'exécution barre par barre, commun au backtest et au paper trading.

Règles fixes, que la stratégie ne peut pas contourner :
  - décision à la clôture de la barre i, exécution à l'ouverture de la barre i+1 ;
  - une seule position à la fois, jamais de renfort sur une position perdante ;
  - taille calculée pour risquer `risk_pct` du capital jusqu'au stop, plafonnée par `max_leverage` ;
  - si le stop et une cible sont touchés dans la même barre, le stop est compté en premier ;
  - un écart d'ouverture au-delà du stop est exécuté au prix d'ouverture (pire que le stop) ;
  - perte journalière maximale, nombre maximal de trades par jour, pause après une perte ;
  - coupe-circuit : au-delà de `max_dd_pct` de recul depuis le plus haut, tout s'arrête.
"""
from dataclasses import dataclass, field
import math
import numpy as np
import pandas as pd
from .config import Config


@dataclass
class Result:
    trades: pd.DataFrame
    equity: pd.Series
    killed_at: object = None
    skipped: dict = field(default_factory=dict)


def run(df: pd.DataFrame, atr, long_sig, short_sig, cfg: Config, blackout=None) -> Result:
    o, h, l, c = (df[k].values for k in ("open", "high", "low", "close"))
    atr = np.asarray(atr, dtype=float)
    long_sig, short_sig = np.asarray(long_sig, dtype=bool), np.asarray(short_sig, dtype=bool)
    t = df.index
    days = t.normalize().asi8
    n = len(df)
    def lim(price):   # demi-écart payé sur un ordre à cours limité
        return cfg.spread / 2.0 + price * cfg.spread_bps / 2e4

    def mkt(price):   # demi-écart + glissement payés sur un ordre au marché ou un stop
        return lim(price) + cfg.slippage + price * cfg.slippage_bps / 1e4
    fx = cfg.fx

    bal = cfg.start_equity
    peak = bal
    killed_at = None
    pos = None
    trades = []
    equity = np.empty(n)
    day, day_start, day_pnl, day_trades = None, bal, 0.0, 0
    cooldown_until = -1
    skipped = {"taille_min": 0, "perte_jour": 0, "max_trades_jour": 0, "pause": 0, "annonce": 0}

    def fee(price, units):
        return price * units * fx * cfg.commission_bps / 1e4

    def close_part(units, price, reason, i):
        nonlocal bal, day_pnl
        pnl = pos["side"] * (price - pos["entry"]) * units * fx - fee(price, units)
        bal += pnl
        day_pnl += pnl
        pos["pnl"] += pnl
        pos["units"] -= units
        pos["exits"].append(reason)
        if pos["units"] <= 1e-12:
            finish(price, i)

    def finish(price, i):
        nonlocal pos, cooldown_until
        p = pos
        trades.append({
            "entry_time": t[p["i0"]], "exit_time": t[i], "side": "long" if p["side"] == 1 else "short",
            "entry": p["entry"], "exit": price, "stop": p["stop0"], "units": p["units0"],
            "pnl": p["pnl"], "r": p["pnl"] / p["risk"], "bars": i - p["i0"], "reason": "+".join(p["exits"]),
        })
        if p["pnl"] < 0:
            cooldown_until = i + cfg.cooldown_bars
        pos = None

    for i in range(n):
        if days[i] != day:
            if pos is not None and day is not None:  # swap de la nuit
                sw = pos["units"] * (cfg.swap_long if pos["side"] == 1 else cfg.swap_short) * fx
                bal += sw
                pos["pnl"] += sw
            day, day_start, day_pnl, day_trades = days[i], bal, 0.0, 0

        # --- entrée à l'ouverture, sur le signal de la barre précédente
        if pos is None and i > 0 and killed_at is None:
            side = 1 if long_sig[i - 1] else (-1 if short_sig[i - 1] else 0)
            a = atr[i - 1]
            if side and a > 0 and math.isfinite(a):
                if blackout is not None and blackout[i]:
                    skipped["annonce"] += 1
                elif i <= cooldown_until:
                    skipped["pause"] += 1
                elif day_trades >= cfg.max_trades_day:
                    skipped["max_trades_jour"] += 1
                elif day_pnl <= -cfg.daily_loss_pct / 100.0 * day_start:
                    skipped["perte_jour"] += 1
                else:
                    entry = o[i] + side * mkt(o[i])
                    dist = cfg.atr_stop * a
                    units = bal * cfg.risk_pct / 100.0 / (dist * fx)
                    units = min(units, bal * cfg.max_leverage / (entry * fx))
                    units = math.floor(units / cfg.size_step + 1e-9) * cfg.size_step
                    if units < cfg.min_size:
                        skipped["taille_min"] += 1
                    else:
                        f0 = fee(entry, units)
                        bal -= f0
                        day_pnl -= f0
                        day_trades += 1
                        pos = {"side": side, "entry": entry, "stop": entry - side * dist, "stop0": entry - side * dist,
                               "t1": entry + side * cfg.t1_r * dist, "t2": entry + side * cfg.t2_r * dist,
                               "units": units, "units0": units, "i0": i, "t1_done": False, "pnl": -f0,
                               "risk": units * dist * fx, "exits": []}

        # --- gestion de la position sur la barre courante
        if pos is not None:
            s = pos["side"]
            stop_hit = l[i] <= pos["stop"] if s == 1 else h[i] >= pos["stop"]
            if stop_hit:
                px = pos["stop"]
                if i > pos["i0"] and ((s == 1 and o[i] < px) or (s == -1 and o[i] > px)):
                    px = o[i]  # écart d'ouverture
                close_part(pos["units"], px - s * mkt(px), "seuil" if pos["t1_done"] else "stop", i)
            else:
                reach = (lambda p: h[i] >= p) if s == 1 else (lambda p: l[i] <= p)
                if not pos["t1_done"] and reach(pos["t1"]):
                    part = min(pos["units"], max(cfg.min_size, math.floor(pos["units0"] * cfg.t1_frac / cfg.size_step + 1e-9) * cfg.size_step))
                    pos["t1_done"] = True
                    if cfg.breakeven_after_t1:
                        pos["stop"] = pos["entry"]
                    close_part(part, pos["t1"] - s * lim(pos["t1"]), "cible1", i)
                if pos is not None and reach(pos["t2"]):
                    close_part(pos["units"], pos["t2"] - s * lim(pos["t2"]), "cible2", i)
                elif pos is not None and i - pos["i0"] >= cfg.max_bars:
                    close_part(pos["units"], c[i] - s * mkt(c[i]), "temps", i)

        eq = bal + (pos["side"] * (c[i] - pos["entry"]) * pos["units"] * fx if pos is not None else 0.0)
        peak = max(peak, eq)
        if killed_at is None and peak > 0 and (peak - eq) / peak >= cfg.max_dd_pct / 100.0:
            killed_at = t[i]
            if pos is not None:
                close_part(pos["units"], c[i] - pos["side"] * mkt(c[i]), "coupe-circuit", i)
                eq = bal
        equity[i] = eq

    if pos is not None:  # fin des données : clôture au dernier prix
        close_part(pos["units"], c[-1] - pos["side"] * mkt(c[-1]), "fin", n - 1)
        equity[-1] = bal
    cols = ["entry_time", "exit_time", "side", "entry", "exit", "stop", "units", "pnl", "r", "bars", "reason"]
    return Result(pd.DataFrame(trades, columns=cols), pd.Series(equity, index=t, name="equity"), killed_at, skipped)
