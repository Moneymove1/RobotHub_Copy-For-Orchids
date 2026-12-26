"""Serveur local de la plateforme. N'écoute que sur 127.0.0.1 : rien n'est exposé sur Internet.

Lancer :  python -m tpbot serve   puis ouvrir  http://127.0.0.1:8765
Le mot de passe MT5 reste en mémoire le temps de la connexion ; il n'est jamais écrit sur le disque ni dans le journal.
"""
import json
import math
import mimetypes
import secrets
import shutil
import threading
import time
import tomllib
from dataclasses import asdict, replace
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse, parse_qs
import pandas as pd
from .config import Config
from .trader import Trader, LiveConfig, StrategySpec
from .broker import MT5Broker, SimBroker, BrokerError
from . import data, econ, stats, indicators as ind, strategies

WEB = Path(__file__).parent / "web"
TF_MIN = {"1min": 1, "5min": 5, "15min": 15, "1h": 60, "4h": 240}
CAPS = {"risk_pct": (0.1, 2.0), "daily_loss_pct": (0.5, 6.0), "max_dd_pct": (3.0, 25.0), "max_trades_day": (1, 12), "cooldown_bars": (0, 48), "max_leverage": (1.0, 20.0)}
LIVE_CAPS = {"max_spread": (0.1, 3.0), "news_before_min": (0, 240), "news_after_min": (0, 240), "friday_stop_hour": (0, 23)}


def clean(o):
    """Rend un objet sérialisable : NaN et infinis deviennent null."""
    if isinstance(o, float):
        return o if math.isfinite(o) else None
    if isinstance(o, dict):
        return {k: clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [clean(v) for v in o]
    if hasattr(o, "item"):
        return clean(o.item())
    return o


class App:
    def __init__(self, root):
        self.root = Path(root)
        self.lock = threading.RLock()
        self.token = secrets.token_hex(16)
        self.broker = self.trader = self.snap = None
        self.kind, self.error, self.speed = None, None, 1
        self.cfg = Config.load(self.root / "config" / "or_mt5.toml")
        self.live_defaults = tomllib.loads((self.root / "reglages.toml").read_text()) if (self.root / "reglages.toml").exists() else {}
        ui = self.root / "etat" / "ui.json"
        if ui.exists():
            saved = json.loads(ui.read_text())
            self.cfg = replace(self.cfg, **{k: v for k, v in saved.get("cfg", {}).items() if k in CAPS})
            self.live_defaults.update({k: v for k, v in saved.get("live", {}).items() if k in LIVE_CAPS})
        self.strategy = self._load_strategy()
        self.cal, self.cal_path = None, self.root / "data" / "calendar" / "ff.csv"
        self._load_calendar()

    # ---------- stratégie et calendrier
    def _load_strategy(self) -> StrategySpec:
        f = self.root / "strategie.json"
        if f.exists():
            try:
                return StrategySpec(**json.loads(f.read_text()))
            except Exception:
                pass
        return StrategySpec()

    def _load_calendar(self):
        try:
            if self.cal_path.exists():
                self.cal = econ.load(self.cal_path)
        except Exception:
            self.cal = None

    def refresh_calendar(self):
        try:
            if econ.refresh(self.cal_path):
                with self.lock:
                    self._load_calendar()
                    if self.trader:
                        self.trader.cal = self.cal
                        self.trader._news = None
                        self.trader.log("info", "Calendrier économique mis à jour")
        except Exception as e:
            with self.lock:
                if self.trader:
                    self.trader.log("alerte", f"Calendrier économique non mis à jour : {e}")

    # ---------- sessions
    def _start(self, broker, kind, symbol=None):
        live = LiveConfig(**self.live_defaults)
        if symbol:
            live.symbol = symbol
        live.mode = "observation"
        store = self.root / "etat" / kind
        if kind == "replay":
            shutil.rmtree(store, ignore_errors=True)
        self.broker, self.kind, self.error = broker, kind, None
        self.trader = Trader(broker, self.cfg, live, store=store, strategy=self.strategy, calendar=self.cal)
        if kind == "replay":
            self.trader.autosave = False
            self.trader.prepare_sim(broker.frame(self.strategy.tf_min))
        self.trader.log("info", f"Connecté : {broker.name}. Stratégie : {self.strategy.label}. Mode observation.", broker.tick(live.symbol)[2])
        self.snap = self.trader.step()

    def connect(self, body):
        with self.lock:
            self.disconnect()
            if body.get("kind") == "replay":
                df = None
                p = self.root / "data" / "XAUUSD_15m.csv"
                if p.exists():
                    df = data.load(p)
                if df is None:
                    df = data.synthetic(60000, seed=int(time.time()) % 1000)
                self._start(SimBroker(df, start=min(18000, len(df) // 3), balance=10000.0), "replay")
            else:
                b = MT5Broker()
                b.connect(body["login"], body["password"], body["server"], body.get("path") or None)
                self._start(b, "mt5", body.get("symbol") or None)
            return {"ok": True}

    def disconnect(self):
        with self.lock:
            if self.broker:
                self.broker.close_connection()
            self.broker = self.trader = self.snap = None
            self.kind = None
            return {"ok": True}

    def action(self, name, body):
        with self.lock:
            if name == "settings":
                return self.set_settings(body)
            if name == "strategy":
                return self.set_strategy(body)
            if not self.trader:
                return {"ok": False, "error": "Aucun compte connecté"}
            t = self.trader
            if name == "mode":
                if body.get("mode") not in ("observation", "auto"):
                    return {"ok": False, "error": "Mode inconnu"}
                t.live.mode = body["mode"]
                t.log("info", "Mode automatique activé" if body["mode"] == "auto" else "Mode observation : aucun ordre", self.snap["now"] if self.snap else None)
            elif name == "kill":
                t.kill("arrêt d'urgence demandé depuis la plateforme", self.snap["now"] if self.snap else None)
            elif name == "rearm":
                t.rearm()
            elif name == "close_all":
                t.close_all("manuel")
                t.log("info", "Fermeture manuelle de l'opération en cours", self.snap["now"] if self.snap else None)
            elif name == "speed":
                self.speed = max(0, min(96, int(body.get("speed", 1))))
            elif name == "forward":
                if self.kind != "replay":
                    return {"ok": False, "error": "Avance rapide disponible en simulation seulement"}
                for _ in range(max(1, min(120000, int(body.get("bars", 2000))))):
                    if not self.broker.advance(1):
                        break
                    self.snap = t.step()
            return {"ok": True}

    def set_settings(self, body):
        cfg, live = {}, {}
        for k, (lo, hi) in CAPS.items():
            if k in body:
                v = float(body[k])
                if not lo <= v <= hi:
                    return {"ok": False, "error": f"{k} doit rester entre {lo} et {hi}"}
                cfg[k] = int(v) if k in ("max_trades_day", "cooldown_bars") else v
        for k, (lo, hi) in LIVE_CAPS.items():
            if k in body:
                v = float(body[k])
                if not lo <= v <= hi:
                    return {"ok": False, "error": f"{k} doit rester entre {lo} et {hi}"}
                live[k] = v if k == "max_spread" else int(v)
        self.cfg = replace(self.cfg, **cfg)
        self.live_defaults.update(live)
        if self.trader:
            self.trader.cfg = replace(self.trader.cfg, **cfg)
            for k, v in live.items():
                setattr(self.trader.live, k, v)
            self.trader.log("info", "Réglages de risque modifiés : " + ", ".join(f"{k} = {v}" for k, v in {**cfg, **live}.items()), self.snap["now"] if self.snap else None)
        (self.root / "etat").mkdir(exist_ok=True)
        (self.root / "etat" / "ui.json").write_text(json.dumps({"cfg": {k: getattr(self.cfg, k) for k in CAPS}, "live": {k: self.live_defaults[k] for k in LIVE_CAPS if k in self.live_defaults}}))
        return {"ok": True}

    def set_strategy(self, body):
        src = self.root / "out" / ("sweep2.json" if int(body.get("round", 2)) == 2 else "sweep.json")
        if not src.exists():
            return {"ok": False, "error": "Résultats de recherche introuvables"}
        rows = json.loads(src.read_text())["rows"]
        row = next((r for r in rows if r["id"] == int(body["id"])), None)
        if row is None:
            return {"ok": False, "error": "Variante introuvable"}
        if self.trader and self.trader.s["legs"]:
            return {"ok": False, "error": "Ferme l'opération en cours avant de changer de stratégie"}
        ex = {"serré": dict(atr_stop=1.0, t1_r=1.0, t2_r=1.5, max_bars=24), "équilibré": dict(atr_stop=1.5, t1_r=1.0, t2_r=2.0, max_bars=96), "tendance": dict(atr_stop=2.0, t1_r=1.5, t2_r=4.0, max_bars=240),
              "large": dict(atr_stop=3.0, t1_r=2.0, t2_r=6.0, max_bars=480), "très large": dict(atr_stop=4.0, t1_r=3.0, t2_r=10.0, max_bars=900)}[row["exit"]]
        label = f"{strategies.LABEL[row['name']]} · {row['tf']} · {row['exit']}" + (" · achat seul" if row["dir"] == "achat seul" else "") + (" · tendance journalière" if row.get("htf") else "")
        self.strategy = StrategySpec(name=row["name"], params=row["params"], tf_min=TF_MIN[row["tf"]], exit=ex, direction=row["dir"], session=bool(row.get("session")), htf=bool(row.get("htf")),
                                     label=label, status="validée" if row.get("confirmed") else "en observation")
        (self.root / "strategie.json").write_text(json.dumps(asdict(self.strategy), ensure_ascii=False, indent=1))
        if self.kind == "replay":
            self.connect({"kind": "replay"})
        elif self.trader:
            self._start(self.broker, "mt5", self.trader.live.symbol)
        return {"ok": True}

    def loop(self):
        last_cal = 0.0
        while True:
            if time.time() - last_cal > 6 * 3600:
                last_cal = time.time()
                threading.Thread(target=self.refresh_calendar, daemon=True).start()
            pause = 1.0
            with self.lock:
                if self.trader:
                    try:
                        if self.kind == "replay":
                            for _ in range(self.speed):
                                if not self.broker.advance(1):
                                    break
                                self.snap = self.trader.step()
                        else:
                            self.snap = self.trader.step()
                            pause = 2.0
                        self.error = None
                    except BrokerError as e:
                        self.error = str(e)
                    except Exception as e:  # la boucle ne doit jamais mourir en silence
                        self.error = f"Erreur interne : {e}"
                        self.trader.log("erreur", self.error)
            time.sleep(pause)

    # ---------- lectures
    def state(self):
        with self.lock:
            return {"connected": self.trader is not None, "kind": self.kind, "error": self.error, "speed": self.speed, "snap": self.snap,
                    "strategy": asdict(self.strategy), "calendar_loaded": self.cal is not None}

    def bars(self, tf, n):
        with self.lock:
            if not self.trader:
                return {"bars": []}
            t = self.trader
            df = self.broker.bars(t.live.symbol, tf, n + 250, forming=True) if self.kind == "mt5" else self.broker.bars(t.live.symbol, tf, n + 250)
            tf_real = int((df.index[1] - df.index[0]).total_seconds() // 60) if len(df) > 1 else tf
            e20, e50, e200, rsi = ind.ema(df.close, 20), ind.ema(df.close, 50), ind.ema(df.close, 200), ind.rsi(df.close, 14)
            df = df.tail(n)
            ts = [int(x.timestamp()) for x in df.index]
            t0 = ts[0] if ts else 0
            marks = []
            for tr in t.s["trades"]:
                if tr["t_close"] >= t0:
                    marks.append({"t": tr["t_open"], "kind": "in", "side": tr["side"], "price": tr["entry"]})
                    marks.append({"t": tr["t_close"], "kind": "out", "side": tr["side"], "pnl": tr["pnl"], "r": tr["r"]})
            g = next(iter(t.s["groups"].values()), None)
            if g:
                marks.append({"t": g["t0"], "kind": "in", "side": g["side"], "price": g["entry"]})
            col = lambda s: [None if pd.isna(v) else round(float(v), 3) for v in s.loc[df.index]]
            return {"tf": tf_real, "t": ts, "o": df.open.round(3).tolist(), "h": df.high.round(3).tolist(), "l": df.low.round(3).tolist(), "c": df.close.round(3).tolist(),
                    "v": df.volume.round(2).tolist(), "ema20": col(e20), "ema50": col(e50), "ema200": col(e200), "rsi": col(rsi), "marks": marks,
                    "levels": {k: g[k] for k in ("entry", "sl", "t1", "t2", "side")} if g else None}

    def stats(self, days):
        with self.lock:
            if not self.trader:
                return {"n": 0, "trades": []}
            out = stats.compute(self.trader.s["trades"], days)
            out["trades"] = self.trader.s["trades"][-500:][::-1]
            out["skips"] = self.trader.s["skips"]
            out["equity"] = self.trader.s["equity"][-3000:]
            out["start_balance"] = self.trader.s["start_balance"]
            return out

    def market(self):
        with self.lock:
            if not self.trader:
                return {"rows": []}
            rows = []
            for tf, name in ((15, "15 min"), (60, "1 h"), (240, "4 h"), (1440, "1 jour")):
                try:
                    df = self.broker.bars(self.trader.live.symbol, tf, 320)
                except Exception:
                    continue
                if len(df) < 60:
                    continue
                c = df.close
                e20, e50, e200 = (float(ind.ema(c, n).iloc[-1]) if len(c) >= n else None for n in (20, 50, 200))
                px = float(c.iloc[-1])
                a = float(ind.atr(df.high, df.low, c, 14).iloc[-1])
                adx = float(ind.adx(df.high, df.low, c, 14)[0].iloc[-1])
                trend = "haussière" if e50 and e200 and px > e50 > e200 else "baissière" if e50 and e200 and px < e50 < e200 else "neutre"
                rows.append({"tf": name, "close": px, "chg_pct": (px / float(c.iloc[-2]) - 1) * 100, "ema20": e20, "ema50": e50, "ema200": e200, "rsi": float(ind.rsi(c, 14).iloc[-1]), "adx": adx,
                             "atr": a, "atr_pct": a / px * 100, "trend": trend, "hi20": float(df.high.tail(20).max()), "lo20": float(df.low.tail(20).min())})
            return {"rows": rows}

    def calendar(self):
        with self.lock:
            now = self.snap["now"] if self.snap else int(time.time())
            if self.cal is None:
                return {"loaded": False, "events": [], "now": now}
            live = self.trader.live if self.trader else LiveConfig(**self.live_defaults)
            return {"loaded": True, "now": now, "events": econ.window(self.cal, now, back_h=18, ahead_h=24 * 8), "state": econ.state(self.cal, now, live.news_before_min, live.news_after_min),
                    "before": live.news_before_min, "after": live.news_after_min, "count": int(len(self.cal)), "last": str(self.cal.t.max())[:10]}

    def lab(self):
        out = {"sweep": None, "round2": None, "gate": None}
        compact = lambda r: {k: r.get(k) for k in ("id", "name", "params", "tf", "exit", "dir", "session", "htf", "train", "val", "test", "selected", "confirmed", "base")} | {"label": strategies.LABEL.get(r["name"], r["name"])}
        f1 = self.root / "out" / "sweep.json"
        if f1.exists():
            d = json.loads(f1.read_text())
            rows = d["rows"]
            by = {}
            for tf in ("1min", "5min", "15min", "1h", "4h"):
                v = sorted(r["all"]["r"] for r in rows if r["tf"] == tf and r["all"]["r"] is not None and r["all"]["n"] >= 50)
                if v:
                    by[tf] = {"essais": len(v), "median_r": v[len(v) // 2], "positifs_pct": sum(1 for x in v if x > 0) / len(v) * 100}
            fam = {}
            for r in rows:
                if r["all"]["r"] is None or r["all"]["n"] < 50:
                    continue
                f = fam.setdefault(r["name"], {"label": strategies.LABEL.get(r["name"], r["name"]), "essais": 0, "sum": 0.0, "best": -9, "pos": 0})
                f["essais"] += 1; f["sum"] += r["all"]["r"]; f["best"] = max(f["best"], r["all"]["r"]); f["pos"] += r["all"]["r"] > 0
            nin = sum(r["news"]["n_in"] for r in rows); nout = sum(r["news"]["n_out"] for r in rows)
            news = {"n_in": nin, "n_out": nout, "r_in": sum((r["news"]["r_in"] or 0) * r["news"]["n_in"] for r in rows) / max(nin, 1), "r_out": sum((r["news"]["r_out"] or 0) * r["news"]["n_out"] for r in rows) / max(nout, 1)}
            top = sorted([r for r in rows if r["train"]["n"] >= 80 and r["train"]["t"] is not None], key=lambda r: -r["train"]["t"])[:25]
            out["sweep"] = {"meta": d["meta"], "by_tf": by, "families": sorted(({"label": f["label"], "essais": f["essais"], "avg_r": f["sum"] / f["essais"], "best_r": f["best"], "positifs": f["pos"]} for f in fam.values()), key=lambda x: -x["avg_r"]),
                            "news": news, "top": [compact(r) for r in top]}
        f2 = self.root / "out" / "sweep2.json"
        if f2.exists():
            d = json.loads(f2.read_text())
            rows = d["rows"]
            ids = set(d["meta"].get("portefeuille_ids", []))
            top = sorted([r for r in rows if r["train"]["n"] >= 60 and r["train"]["t"] is not None], key=lambda r: -r["train"]["t"])[:30]
            out["round2"] = {"meta": d["meta"], "picks": [compact(r) for r in rows if r["id"] in ids], "top": [compact(r) for r in top]}
        g = self.root / "out" / "xauusd" / "rapport.json"
        if g.exists():
            rep = json.loads(g.read_text())
            out["gate"] = rep.get("HISTORIQUE COMPLET", {}).get("gate")
        return out

    def settings(self):
        with self.lock:
            live = self.trader.live if self.trader else LiveConfig(**self.live_defaults)
            cfg = self.trader.cfg if self.trader else self.cfg
            return {"cfg": {k: getattr(cfg, k) for k in CAPS}, "caps": CAPS, "live": {k: getattr(live, k) for k in LIVE_CAPS}, "live_caps": LIVE_CAPS, "symbol": live.symbol,
                    "live_unlocked": live.live_unlocked, "strategy": asdict(self.strategy), "exits": {k: getattr(cfg, k) for k in ("atr_stop", "t1_r", "t2_r", "max_bars")}}


def make_handler(app: App):
    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _send(self, code, body, ctype="application/json; charset=utf-8"):
            raw = body.encode("utf-8") if isinstance(body, str) else body
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(raw)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(raw)

        def _json(self, obj):
            self._send(200, json.dumps(clean(obj), ensure_ascii=False, default=str))

        def do_GET(self):
            u = urlparse(self.path)
            q = {k: v[0] for k, v in parse_qs(u.query).items()}
            try:
                if u.path in ("/", "/index.html"):
                    return self._send(200, (WEB / "index.html").read_text(encoding="utf-8").replace("__TOKEN__", app.token), "text/html; charset=utf-8")
                if u.path.startswith("/assets/"):
                    f = (WEB / u.path[len("/assets/"):]).resolve()
                    if WEB.resolve() not in f.parents or not f.is_file():
                        return self._send(404, "introuvable", "text/plain; charset=utf-8")
                    return self._send(200, f.read_bytes(), (mimetypes.guess_type(f.name)[0] or "application/octet-stream") + ("; charset=utf-8" if f.suffix in (".js", ".css") else ""))
                if u.path == "/api/state":
                    return self._json(app.state())
                if u.path == "/api/bars":
                    return self._json(app.bars(int(q.get("tf", 15)), max(50, min(3000, int(q.get("n", 600))))))
                if u.path == "/api/stats":
                    return self._json(app.stats(int(q.get("days", 0))))
                if u.path == "/api/market":
                    return self._json(app.market())
                if u.path == "/api/calendar":
                    return self._json(app.calendar())
                if u.path == "/api/lab":
                    return self._json(app.lab())
                if u.path == "/api/settings":
                    return self._json(app.settings())
            except BrokerError as e:
                return self._send(200, json.dumps({"error": str(e)}, ensure_ascii=False))
            self._send(404, '{"error":"introuvable"}')

        def do_POST(self):
            if self.headers.get("X-Token") != app.token:
                return self._send(403, '{"ok":false,"error":"jeton invalide"}')
            n = int(self.headers.get("Content-Length") or 0)
            try:
                body = json.loads(self.rfile.read(n) or b"{}")
            except ValueError:
                return self._send(400, '{"ok":false,"error":"requête illisible"}')
            name = self.path.rsplit("/", 1)[-1]
            try:
                if name == "connect":
                    r = app.connect(body)
                elif name == "disconnect":
                    r = app.disconnect()
                elif name in ("mode", "kill", "rearm", "speed", "forward", "close_all", "settings", "strategy"):
                    r = app.action(name, body)
                else:
                    return self._send(404, '{"ok":false,"error":"action inconnue"}')
            except BrokerError as e:
                r = {"ok": False, "error": str(e)}
            except (KeyError, ValueError, TypeError) as e:
                r = {"ok": False, "error": f"Requête invalide : {e}"}
            self._send(200, json.dumps(r, ensure_ascii=False))

    return H


def serve(root=".", port=8765):
    app = App(root)
    threading.Thread(target=app.loop, daemon=True).start()
    srv = ThreadingHTTPServer(("127.0.0.1", port), make_handler(app))
    print(f"Plateforme : http://127.0.0.1:{port}   (Ctrl+C pour arrêter)")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        app.disconnect()
