"""Statistiques du journal de trades : indicateurs clés, courbe, calendrier, répartitions."""
import time
from collections import defaultdict


def _agg(rows):
    n = len(rows)
    if not n:
        return {"n": 0, "pnl": 0.0, "win_rate": None, "avg_r": None}
    wins = sum(1 for t in rows if t["pnl"] > 0)
    return {"n": n, "pnl": round(sum(t["pnl"] for t in rows), 2), "win_rate": wins / n * 100, "avg_r": sum(t["r"] for t in rows) / n}


def compute(trades: list, days: int = 0) -> dict:
    if days and trades:
        t_min = trades[-1]["t_close"] - days * 86400
        trades = [t for t in trades if t["t_close"] >= t_min]
    n = len(trades)
    out = {"n": n, "days": days}
    if not n:
        return out
    wins = [t for t in trades if t["pnl"] > 0]
    losses = [t for t in trades if t["pnl"] < 0]
    gp, gl = sum(t["pnl"] for t in wins), -sum(t["pnl"] for t in losses)
    out.update({
        "net": round(gp - gl, 2), "wins": len(wins), "losses": len(losses), "flat": n - len(wins) - len(losses),
        "win_rate": len(wins) / n * 100, "profit_factor": gp / gl if gl > 0 else None,
        "avg_win": gp / len(wins) if wins else 0.0, "avg_loss": -gl / len(losses) if losses else 0.0,
        "payoff": (gp / len(wins)) / (gl / len(losses)) if wins and losses else None,
        "expectancy": (gp - gl) / n, "avg_r": sum(t["r"] for t in trades) / n, "total_r": sum(t["r"] for t in trades),
        "best": max(t["pnl"] for t in trades), "worst": min(t["pnl"] for t in trades),
        "avg_dur": sum(t["dur"] for t in trades) / n,
    })
    cum, peak, dd, curve, streak, worst_streak, cur = 0.0, 0.0, 0.0, [], 0, 0, 0
    for t in trades:
        cum += t["pnl"]
        peak = max(peak, cum)
        dd = max(dd, peak - cum)
        curve.append([t["t_close"], round(cum, 2), round(cum - peak, 2)])
        streak = streak + 1 if t["pnl"] < 0 else 0
        worst_streak = max(worst_streak, streak)
        cur = (cur + 1 if cur >= 0 else 1) if t["pnl"] > 0 else (cur - 1 if cur <= 0 else -1) if t["pnl"] < 0 else cur
    out.update({"max_dd": round(dd, 2), "max_losing_streak": worst_streak, "current_streak": cur, "curve": curve})

    daily = defaultdict(lambda: {"pnl": 0.0, "n": 0, "r": 0.0})
    for t in trades:
        d = daily[time.strftime("%Y-%m-%d", time.gmtime(t["t_close"]))]
        d["pnl"] += t["pnl"]; d["n"] += 1; d["r"] += t["r"]
    out["daily"] = {k: {"pnl": round(v["pnl"], 2), "n": v["n"], "r": round(v["r"], 2)} for k, v in sorted(daily.items())}
    out["trading_days"] = len(daily)
    out["green_days"] = sum(1 for v in daily.values() if v["pnl"] > 0)

    def group(key):
        g = defaultdict(list)
        for t in trades:
            g[key(t)].append(t)
        return {str(k): _agg(v) for k, v in sorted(g.items(), key=lambda kv: str(kv[0]))}

    out["by_reason"] = group(lambda t: t["reason"])
    out["by_session"] = group(lambda t: t["session"])
    out["by_side"] = group(lambda t: "Achat" if t["side"] == "buy" else "Vente")
    out["by_weekday"] = group(lambda t: time.gmtime(t["t_open"]).tm_wday)
    out["by_hour"] = group(lambda t: "%02d" % time.gmtime(t["t_open"]).tm_hour)
    sc = defaultdict(list)
    for t in trades:
        sc[min(t["score"] // 20, 4)].append(t)
    out["by_score"] = {("%d à %d" % (k * 20, k * 20 + 19)) if k < 4 else "80 à 100": _agg(v) for k, v in sorted(sc.items())}
    edges = [-1e9, -1.0, -0.5, 0.0, 0.5, 1.0, 1.5, 2.0, 1e9]
    labels = ["≤ -1 R", "-1 à -0,5 R", "-0,5 à 0 R", "0 à 0,5 R", "0,5 à 1 R", "1 à 1,5 R", "1,5 à 2 R", "> 2 R"]
    dist = [0] * 8
    for t in trades:
        for i in range(8):
            if edges[i] < t["r"] <= edges[i + 1]:
                dist[i] += 1
                break
    out["r_dist"] = [{"label": labels[i], "n": dist[i], "neg": i < 3} for i in range(8)]
    return out
