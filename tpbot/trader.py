"""Boucle de trading en direct : lit le marché, évalue la stratégie active, applique les règles de risque, passe les ordres.

Règles que la boucle ne contourne jamais :
  - mode « observation » : aucun ordre ;
  - compte réel : aucun ordre tant que `live_unlocked` n'est pas activé à la main dans les réglages ;
  - chaque ordre part avec son stop chez le courtier ;
  - une seule opération à la fois, jamais de renfort ;
  - pas d'entrée autour d'une annonce économique majeure, ni si l'écart est trop large, ni le vendredi soir ;
  - perte journalière maximale, nombre maximal d'opérations par jour, pause après une perte ;
  - coupe-circuit : au-delà du recul maximal, tout est fermé et le système reste arrêté jusqu'au réarmement manuel.
"""
from dataclasses import dataclass, field, replace, asdict
import json
import time
from pathlib import Path
import numpy as np
import pandas as pd
from .config import Config
from . import signals, strategies, econ
from .broker import floor_step


@dataclass
class LiveConfig:
    symbol: str = "XAUUSD.s"
    tf_min: int = 15
    magic: int = 2606001
    mode: str = "observation"     # "observation" ou "auto"
    max_spread: float = 0.60      # en unités de prix ; au-delà, pas d'entrée
    live_unlocked: bool = False   # doit être mis à true à la main pour trader un compte réel
    friday_stop_hour: int = 19    # plus d'entrée le vendredi après cette heure (heure du serveur)
    news_before_min: int = 30     # blocage avant une annonce majeure
    news_after_min: int = 30      # blocage après
    bars: int = 900


@dataclass
class StrategySpec:
    """Stratégie active. `name` vide = score à 5 confirmations avec les réglages de Config."""
    name: str = ""
    params: dict = field(default_factory=dict)
    tf_min: int = 15
    exit: dict = field(default_factory=dict)        # atr_stop, t1_r, t2_r, max_bars
    direction: str = "les deux"                     # ou "achat seul"
    session: bool = False                           # n'entrer qu'entre 7 h et 21 h UTC
    htf: bool = False                               # n'entrer que dans le sens de la tendance journalière
    label: str = "Score à 5 confirmations"
    status: str = "non validée"

    def apply(self, df: pd.DataFrame):
        ls, ss = strategies.REGISTRY[self.name](df, **self.params)
        ls, ss = np.asarray(ls.fillna(False), bool), np.asarray(ss.fillna(False), bool)
        if self.direction == "achat seul":
            ss = np.zeros(len(df), bool)
        if self.session:
            ok = (df.index.hour >= 7) & (df.index.hour < 21)
            ls, ss = ls & ok, ss & ok
        if self.htf:
            up, dn = strategies.htf_filter(df)
            ls, ss = ls & up, ss & dn
        return ls, ss


def session_of(ts: int) -> str:
    h = time.gmtime(ts).tm_hour
    return "Asie" if h < 7 or h >= 21 else "Londres" if h < 12 else "New York"


class Trader:
    def __init__(self, broker, cfg: Config, live: LiveConfig, store=None, strategy: StrategySpec = None, calendar=None):
        self.b, self.live = broker, live
        self.strategy = strategy or StrategySpec(tf_min=live.tf_min)
        self.cfg = replace(cfg, **self.strategy.exit) if self.strategy.exit else cfg
        self.live.tf_min = self.strategy.tf_min
        self.cal = calendar
        self._news = econ.prepare(calendar) if calendar is not None else None
        self.autosave = True
        self.store = Path(store) if store else None
        self.s = {"peak": None, "killed": False, "kill_reason": None, "day": None, "day_start": None, "day_trades": 0, "day_pnl": 0.0,
                  "cooldown_until": 0, "last_bar": None, "legs": {}, "groups": {}, "trades": [], "equity": [], "gid": 0, "skips": {}, "closing": {}, "start_balance": None}
        self.journal = []
        self.analysis = None
        self.pre = None            # signaux précalculés (simulation)
        self.news = {"blocked": False, "reason": None, "next": None}
        if self.store:
            self.store.mkdir(parents=True, exist_ok=True)
            f = self.store / "etat.json"
            if f.exists():
                try:
                    self.s.update(json.loads(f.read_text()))
                except Exception:
                    self.log("alerte", "État précédent illisible : nouveau départ")

    # ---------- utilitaires
    def log(self, level, msg, t=None):
        e = {"t": int(t or time.time()), "niveau": level, "msg": msg}
        self.journal.append(e)
        del self.journal[:-600]
        if self.store:
            with open(self.store / "journal.jsonl", "a") as f:
                f.write(json.dumps(e, ensure_ascii=False) + "\n")

    def save(self):
        if self.store:
            (self.store / "etat.json").write_text(json.dumps(self.s, ensure_ascii=False))

    def skip(self, reason, side, now):
        self.s["skips"][reason] = self.s["skips"].get(reason, 0) + 1
        self.log("info", f"Signal {'achat' if side == 'buy' else 'vente'} ignoré : {reason}", now)

    def can_trade(self, acct):
        if self.s["killed"]:
            return False, "coupe-circuit déclenché"
        if self.live.mode != "auto":
            return False, "mode observation : aucun ordre"
        if not acct.get("trade_allowed", True):
            return False, "trading automatique désactivé dans MT5"
        if not acct["is_demo"] and not self.live.live_unlocked:
            return False, "compte réel verrouillé : la stratégie n'a pas passé les critères"
        return True, ""

    def close_all(self, why):
        ok = True
        for p in self.b.positions(self.live.symbol, self.live.magic):
            self.s["closing"][str(p["ticket"])] = why
            r = self.b.close(p["ticket"], self.live.symbol, self.live.magic)
            if not r["ok"]:
                ok = False
                self.log("erreur", f"Fermeture impossible du ticket {p['ticket']} : {r['error']}")
        return ok

    def kill(self, reason, now=None):
        self.s["killed"], self.s["kill_reason"] = True, reason
        self.close_all("coupe-circuit")
        self.log("alerte", f"COUPE-CIRCUIT : {reason}. Tout est fermé, le système est arrêté.", now)
        self.save()

    def rearm(self):
        acct = self.b.account()
        self.s.update(killed=False, kill_reason=None, peak=acct["equity"])
        self.log("info", "Coupe-circuit réarmé à la main")
        self.save()

    def prepare_sim(self, df: pd.DataFrame):
        """Précalcule les signaux sur tout l'historique rejoué. Sans fuite du futur : chaque valeur ne dépend que du passé."""
        f = signals.features(df, self.cfg)
        sc = signals.scores(df, f, self.cfg)
        if self.strategy.name:
            ls, ss = self.strategy.apply(df)
        else:
            ls, ss = sc.long_sig.values, sc.short_sig.values
        self.pre = {"f": f, "sc": sc, "ls": pd.Series(ls, df.index), "ss": pd.Series(ss, df.index)}

    # ---------- une itération
    def step(self):
        L, cfg, s = self.live, self.cfg, self.s
        acct = self.b.account()
        spec = self.b.spec(L.symbol)
        bid, ask, now = self.b.tick(L.symbol)
        tf = L.tf_min * 60
        if s["start_balance"] is None:
            s["start_balance"] = acct["balance"]

        day = time.strftime("%Y-%m-%d", time.gmtime(now))
        if day != s["day"]:
            s.update(day=day, day_start=acct["balance"], day_trades=0, day_pnl=0.0)
        s["peak"] = max(s["peak"] or acct["equity"], acct["equity"])
        dd = (s["peak"] - acct["equity"]) / s["peak"] * 100 if s["peak"] else 0.0
        if not s["killed"] and dd >= cfg.max_dd_pct:
            self.kill(f"recul de {dd:.1f} % depuis le sommet", now)
            acct = self.b.account()

        pos = {str(p["ticket"]): p for p in self.b.positions(L.symbol, L.magic)}
        orphans = [t for t in pos if t not in s["legs"]]
        if orphans and L.mode == "auto":
            L.mode = "observation"
            self.log("alerte", f"Position inconnue détectée (ticket {', '.join(orphans)}) : entrées suspendues. Vérifie le compte, puis remets le mode automatique.", now)
        self._reconcile(pos, now, tf)
        self._manage(bid, ask, now, tf)
        if self.cal is not None:
            if self._news is None:
                self._news = econ.prepare(self.cal)
            self.news = econ.state_fast(self._news, now, L.news_before_min, L.news_after_min)

        bars = self.b.bars(L.symbol, L.tf_min, L.bars)
        last = int(bars.index[-1].timestamp())
        if last != s["last_bar"]:
            s["last_bar"] = last
            self._analyse(bars)
            if not s["legs"]:
                self._maybe_enter(acct, spec, bid, ask, now, tf)
        if not s["equity"] or now - s["equity"][-1][0] >= s.get("eq_step", 900):
            s["equity"].append([now, round(acct["equity"], 2)])
            if len(s["equity"]) > 2400:                 # historique long : on garde un point sur deux et on espace les suivants
                s["equity"] = s["equity"][::2]
                s["eq_step"] = s.get("eq_step", 900) * 2
        if self.autosave:
            self.save()
        return self.snapshot(acct, spec, bid, ask, now, dd)

    def _reconcile(self, pos, now, tf):
        s, L = self.s, self.live
        for tk in [t for t in s["legs"] if t not in pos]:
            leg = s["legs"].pop(tk)
            pnl = self.b.closed_pnl(int(tk))
            pnl = float(pnl) if pnl is not None else 0.0
            g = s["groups"][leg["gid"]]
            forced = s["closing"].pop(tk, None)
            if forced:
                why = forced
            elif pnl > 0.02 * g["risk"]:
                why = "cible 1" if leg["role"] == "cible1" else "cible 2"
            elif leg["be"] and abs(pnl) <= 0.15 * g["risk"]:
                why = "seuil"
            else:
                why = "stop"
            g["pnl"] += pnl
            g["open"] -= 1
            g["exits"].append(why)
            s["day_pnl"] += pnl
            self.log("trade", f"Ticket {tk} fermé ({why}) : {pnl:+.2f}", now)
            other = [t for t, l in s["legs"].items() if l["gid"] == leg["gid"]]
            if leg["role"] == "cible1" and pnl > 0 and other and self.cfg.breakeven_after_t1:
                for t in other:
                    r = self.b.modify(int(t), L.symbol, g["entry"], s["legs"][t]["tp"])
                    s["legs"][t]["be"] = bool(r["ok"])
                    if not r["ok"]:
                        self.log("erreur", f"Stop non déplacé : {r['error']}", now)
            if g["open"] == 0:
                s["trades"].append({"id": int(leg["gid"]), "t_open": g["t0"], "t_close": now, "side": g["side"], "lots": g["lots"], "entry": g["entry"], "sl": g["sl"], "t1": g["t1"], "t2": g["t2"],
                                    "pnl": round(g["pnl"], 2), "r": round(g["pnl"] / g["risk"], 3) if g["risk"] else 0.0, "risk": round(g["risk"], 2), "dur": now - g["t0"],
                                    "reason": " + ".join(dict.fromkeys(g["exits"])), "session": g["session"], "score": g["score"], "strategy": g["strategy"]})
                del s["trades"][:-3000]
                del s["groups"][leg["gid"]]
                if g["pnl"] < 0:
                    s["cooldown_until"] = now + self.cfg.cooldown_bars * tf

    def _manage(self, bid, ask, now, tf):
        s, L = self.s, self.live
        for tk, leg in list(s["legs"].items()):
            g = s["groups"][leg["gid"]]
            px = bid if g["side"] == "buy" else ask
            reached_t1 = px >= g["t1"] if g["side"] == "buy" else px <= g["t1"]
            if leg["role"] == "seule" and not leg["be"] and reached_t1 and self.cfg.breakeven_after_t1:
                r = self.b.modify(int(tk), L.symbol, g["entry"], leg["tp"])
                leg["be"] = bool(r["ok"])
            if now - g["t0"] >= self.cfg.max_bars * tf:
                s["closing"][tk] = "temps"
                r = self.b.close(int(tk), L.symbol, L.magic)
                if not r["ok"]:
                    self.log("erreur", f"Fermeture impossible : {r['error']}", now)

    def _analyse(self, bars):
        when = bars.index[-1]
        if self.pre is not None and when in self.pre["sc"].index:
            r, fr = self.pre["sc"].loc[when], self.pre["f"].loc[when]
            lsig, ssig = bool(self.pre["ls"].loc[when]), bool(self.pre["ss"].loc[when])
        else:
            f = signals.features(bars, self.cfg)
            sc = signals.scores(bars, f, self.cfg)
            r, fr = sc.iloc[-1], f.iloc[-1]
            if self.strategy.name:
                ls, ss = self.strategy.apply(bars)
                lsig, ssig = bool(ls[-1]), bool(ss[-1])
            else:
                lsig, ssig = bool(r.long_sig), bool(r.short_sig)
        num = lambda v: None if pd.isna(v) else float(v)
        side = "buy" if lsig else "sell" if ssig else None
        self.analysis = {
            "bar": int(when.timestamp()), "close": float(bars.close.iloc[-1]), "atr": num(fr.atr), "rsi": num(fr.rsi), "adx": num(fr.adx), "vol_rank": num(fr.vol_rank),
            "regime_ok": bool(r.regime_ok), "signal": side, "seuil": self.cfg.threshold,
            "raison": ("signal d'achat" if side == "buy" else "signal de vente") if side else "aucun signal de la stratégie sur cette bougie",
            "long": {"total": int(r.long), "tendance": int(r.trend_l), "momentum": int(r.mom_l), "force": int(r.str_l), "volume": int(r.vol), "h4": int(r.htf_l)},
            "short": {"total": int(r.short), "tendance": int(r.trend_s), "momentum": int(r.mom_s), "force": int(r.str_s), "volume": int(r.vol), "h4": int(r.htf_s)},
        }

    def _maybe_enter(self, acct, spec, bid, ask, now, tf):
        s, L, cfg, a = self.s, self.live, self.cfg, self.analysis
        if not a or not a["signal"] or not a["atr"]:
            return
        side = a["signal"]
        ok, why = self.can_trade(acct)
        if not ok:
            return self.skip(why, side, now)
        gm = time.gmtime(now)
        if self.news["blocked"]:
            return self.skip(self.news["reason"], side, now)
        if ask - bid > L.max_spread:
            return self.skip("écart trop large", side, now)
        if gm.tm_wday == 4 and gm.tm_hour >= L.friday_stop_hour:
            return self.skip("vendredi soir", side, now)
        if now < s["cooldown_until"]:
            return self.skip("pause après une perte", side, now)
        if s["day_trades"] >= cfg.max_trades_day:
            return self.skip("maximum d'opérations du jour", side, now)
        if s["day_pnl"] <= -cfg.daily_loss_pct / 100.0 * (s["day_start"] or acct["balance"]):
            return self.skip("perte journalière maximale", side, now)
        sgn = 1 if side == "buy" else -1
        entry = ask if side == "buy" else bid
        dist = max(cfg.atr_stop * a["atr"], spec["stops"] + (ask - bid))
        sl, t1, t2 = entry - sgn * dist, entry + sgn * cfg.t1_r * dist, entry + sgn * cfg.t2_r * dist
        per_lot = self.b.loss_per_lot(L.symbol, side, entry, sl)
        if per_lot <= 0:
            self.log("erreur", "Calcul du risque incohérent : aucun ordre", now)
            return
        lots = acct["balance"] * cfg.risk_pct / 100.0 / per_lot
        value_per_lot = per_lot / dist * entry                      # valeur d'un lot dans la devise du compte
        lots = floor_step(min(lots, acct["balance"] * cfg.max_leverage / value_per_lot, spec["vol_max"]), spec["vol_step"])
        if lots < spec["vol_min"]:
            return self.skip("taille sous le minimum du courtier", side, now)
        l1 = floor_step(lots * cfg.t1_frac, spec["vol_step"])
        single = l1 < spec["vol_min"] or lots - l1 < spec["vol_min"] or not acct.get("hedging", True)
        plan = [(lots, t2, "seule")] if single else [(l1, t1, "cible1"), (round(lots - l1, 8), t2, "cible2")]
        s["gid"] += 1
        gid = str(s["gid"])
        opened = 0.0
        for vol, tp, role in plan:
            r = self.b.open(L.symbol, side, vol, sl, tp, L.magic, f"tpbot {role}")
            if not r["ok"]:
                self.log("erreur", f"Ordre {side} {vol} refusé : {r['error']}", now)
                continue
            opened += vol
            s["legs"][str(r["ticket"])] = {"gid": gid, "role": role, "tp": tp, "be": False}
        if opened:
            score = a["long" if side == "buy" else "short"]["total"]
            s["groups"][gid] = {"side": side, "entry": entry, "sl": sl, "t1": t1, "t2": t2, "lots": round(opened, 2), "risk": per_lot * opened, "pnl": 0.0, "exits": [],
                                "open": len([1 for l in s["legs"].values() if l["gid"] == gid]), "t0": now, "score": score, "session": session_of(now), "strategy": self.strategy.label}
            s["day_trades"] += 1
            self.log("trade", f"{'ACHAT' if side == 'buy' else 'VENTE'} {opened:.2f} lot à {entry:.2f}, stop {sl:.2f}, cibles {t1:.2f} et {t2:.2f}, risque {per_lot * opened:.2f} {acct['currency']}", now)

    def snapshot(self, acct, spec, bid, ask, now, dd):
        s, cfg, L = self.s, self.cfg, self.live
        ok, why = self.can_trade(acct)
        day_limit = cfg.daily_loss_pct / 100.0 * (s["day_start"] or acct["balance"])
        return {
            "now": now, "account": acct, "spec": spec, "bid": bid, "ask": ask, "spread": round(ask - bid, 3), "symbol": L.symbol, "tf_min": L.tf_min,
            "mode": L.mode, "can_trade": ok, "blocked_reason": why, "killed": s["killed"], "kill_reason": s["kill_reason"], "live_unlocked": L.live_unlocked,
            "analysis": self.analysis, "news": self.news, "strategy": asdict(self.strategy), "start_balance": s["start_balance"],
            "positions": self.b.positions(L.symbol, L.magic), "groups": list(s["groups"].values()),
            "risk": {"risk_pct": cfg.risk_pct, "dd_pct": round(dd, 2), "max_dd_pct": cfg.max_dd_pct, "day_pnl": round(s["day_pnl"], 2), "day_limit": round(day_limit, 2),
                     "day_trades": s["day_trades"], "max_trades_day": cfg.max_trades_day, "max_leverage": cfg.max_leverage, "max_spread": L.max_spread,
                     "cooldown": max(0, s["cooldown_until"] - now), "peak": s["peak"], "atr_stop": cfg.atr_stop, "t1_r": cfg.t1_r, "t2_r": cfg.t2_r, "max_bars": cfg.max_bars,
                     "news_before": L.news_before_min, "news_after": L.news_after_min, "friday_stop_hour": L.friday_stop_hour, "skips": s["skips"]},
            "n_trades": len(s["trades"]), "journal": self.journal[-120:],
        }
