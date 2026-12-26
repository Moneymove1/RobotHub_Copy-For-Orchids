"""Ligne de commande :  python -m tpbot backtest --data fichier.csv --config config/or.toml [--tf 15min] [--full]"""
import argparse
import json
from pathlib import Path
from .config import Config
from . import data, backtest as bt


def fmt(x, nd=2):
    return "n/d" if x is None else f"{x:,.{nd}f}".replace(",", " ")


def report(df, cfg, full=True, label=""):
    res, f, s = bt.backtest(df, cfg)
    m = bt.metrics(res, cfg)
    lines = [f"=== {label}  {df.index[0]:%Y-%m-%d} -> {df.index[-1]:%Y-%m-%d}  ({len(df)} barres, {m['years']:.2f} an) ==="]
    lines.append(f"Trades {m['trades']}  |  résultat net {fmt(m['net_pct'])} %  |  recul max {fmt(m['max_dd_pct'])} %  |  Sharpe {fmt(m['sharpe'])}  |  acheter et garder {fmt(bt.buy_and_hold(df))} %")
    if m["trades"]:
        lo, hi = m["avg_r_ci95"]
        lines.append(f"Réussite {fmt(m['win_rate'], 1)} %  |  gain moyen {fmt(m['avg_r'], 3)} R (intervalle 95 % : {fmt(lo, 3)} à {fmt(hi, 3)})  |  facteur de profit {fmt(m['profit_factor'])}  |  pire série {m['max_losing_streak']} pertes  |  {fmt(m['trades_per_week'], 1)} trades/sem.")
        lines.append(f"Sorties : {json.dumps(m['by_reason'], ensure_ascii=False)}")
    if m["killed_at"]:
        lines.append(f"COUPE-CIRCUIT déclenché le {m['killed_at']} : le système s'est arrêté.")
    lines.append(f"Signaux ignorés : {res.skipped}")
    out = {"metrics": m}
    if full and m["trades"]:
        base = bt.random_baseline(df, f, cfg, m["trades"], m["long_trades"] / m["trades"])
        rob = bt.robustness(df, cfg)
        lines.append(f"Hasard ({base['runs']} tirages, ~{base['avg_trades']:.0f} trades) : résultat médian {fmt(base['net_pct_median'])} %, de {fmt(base['net_pct_p5'])} % à {fmt(base['net_pct_p95'])} % ; gain moyen médian {fmt(base['avg_r_median'], 3)} R")
        lines.append(f"Robustesse : {int((rob.net_pct > 0).sum())}/27 réglages gagnants, résultat net de {rob.net_pct.min()} % à {rob.net_pct.max()} %")
        lines.append("Critères de passage au réel :")
        g = bt.gate(m, base, rob)
        for name, ok, detail in g:
            lines.append(f"  [{'OK ' if ok else 'NON'}] {name} : {detail}")
        lines.append("  VERDICT : " + ("tous les critères sont remplis sur cet historique." if all(ok for _, ok, _ in g) else "NE PAS passer au capital réel."))
        out.update(baseline={k: v for k, v in base.items() if not k.startswith("_")}, robustness=rob.to_dict("records"), gate=[{"critere": a, "ok": bool(b), "detail": d} for a, b, d in g])
    return "\n".join(lines), out, res


def main():
    ap = argparse.ArgumentParser(prog="tpbot")
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("backtest")
    b.add_argument("--data", required=True)
    b.add_argument("--config")
    b.add_argument("--tf", help="rééchantillonner, ex. 15min")
    b.add_argument("--split", type=float, default=0.6, help="part de l'historique réservée au développement")
    b.add_argument("--out", default="out")
    b.add_argument("--quick", action="store_true")
    sv = sub.add_parser("serve")
    sv.add_argument("--port", type=int, default=8765)
    sv.add_argument("--root", default=".")
    a = ap.parse_args()
    if a.cmd == "serve":
        from .server import serve
        return serve(a.root, a.port)
    cfg = Config.load(a.config)
    df = data.load(a.data)
    if a.tf:
        df = data.resample(df, a.tf)
    cut = int(len(df) * a.split)
    Path(a.out).mkdir(exist_ok=True)
    allout = {}
    for label, part in (("DÉVELOPPEMENT", df.iloc[:cut]), ("VALIDATION (jamais vue pendant les réglages)", df.iloc[cut:]), ("HISTORIQUE COMPLET", df)):
        text, out, res = report(part, cfg, full=not a.quick, label=label)
        print(text + "\n")
        allout[label] = out
        if label.startswith("HISTORIQUE"):
            res.trades.to_csv(Path(a.out) / "trades.csv", index=False)
            res.equity.to_csv(Path(a.out) / "equity.csv")
    (Path(a.out) / "rapport.json").write_text(json.dumps(allout, indent=2, ensure_ascii=False, default=str))
    # journal des essais : chaque test compte. Plus on essaie de variantes, plus un bon résultat peut être dû au hasard.
    import dataclasses, datetime
    with open("essais.jsonl", "a") as j:
        m = allout["HISTORIQUE COMPLET"]["metrics"]
        j.write(json.dumps({"date": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"), "donnees": a.data, "tf": a.tf,
                            "config": dataclasses.asdict(cfg), "trades": m["trades"], "net_pct": m["net_pct"], "avg_r": m.get("avg_r")}, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
