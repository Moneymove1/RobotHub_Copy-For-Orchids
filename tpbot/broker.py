"""Courtiers : interface commune, connexion MetaTrader 5, et courtier simulé pour la démonstration et les tests.

MT5Broker utilise le module officiel `MetaTrader5` (Windows uniquement, terminal MT5 ouvert et connecté).
Chaque ordre part avec son stop et sa cible enregistrés chez le courtier : si le programme s'arrête,
la position reste protégée.
"""
import math
import time
import pandas as pd


class BrokerError(Exception):
    pass


def floor_step(x: float, step: float) -> float:
    return round(math.floor(x / step + 1e-9) * step, 8)


class MT5Broker:
    name = "MetaTrader 5"
    TF = {1: "TIMEFRAME_M1", 5: "TIMEFRAME_M5", 15: "TIMEFRAME_M15", 30: "TIMEFRAME_M30", 60: "TIMEFRAME_H1", 240: "TIMEFRAME_H4", 1440: "TIMEFRAME_D1"}
    RETRY = {10004, 10020, 10021}          # requote, prix changé, pas de cotation
    DONE = {10009, 10008, 10010}           # exécuté, placé, exécuté partiellement (compté comme une position ouverte)

    def __init__(self, mt5=None):
        if mt5 is None:
            try:
                import MetaTrader5 as mt5  # type: ignore
            except ImportError as e:
                raise BrokerError("Le module MetaTrader5 n'est pas installé. Il fonctionne sous Windows uniquement : pip install MetaTrader5") from e
        self.mt5 = mt5
        self.connected = False

    def connect(self, login, password, server, path=None):
        kw = {"login": int(login), "password": str(password), "server": str(server)}
        if path:
            kw["path"] = path
        if not self.mt5.initialize(**kw):
            raise BrokerError(f"Connexion MT5 refusée : {self.mt5.last_error()}")
        if self.mt5.account_info() is None:
            raise BrokerError(f"Compte illisible : {self.mt5.last_error()}")
        self.connected = True
        return self.account()

    def close_connection(self):
        if self.connected:
            self.mt5.shutdown()
        self.connected = False

    def account(self) -> dict:
        m = self.mt5
        a, term = m.account_info(), m.terminal_info()
        if a is None:
            raise BrokerError(f"Compte illisible : {m.last_error()}")
        return {
            "login": a.login, "server": a.server, "name": a.name, "currency": a.currency, "leverage": a.leverage,
            "balance": float(a.balance), "equity": float(a.equity), "margin": float(a.margin), "free": float(a.margin_free),
            "level": float(a.margin_level) if a.margin else None,
            "is_demo": a.trade_mode == m.ACCOUNT_TRADE_MODE_DEMO,
            "hedging": getattr(a, "margin_mode", None) == getattr(m, "ACCOUNT_MARGIN_MODE_RETAIL_HEDGING", 2),
            "trade_allowed": bool(a.trade_allowed) and bool(getattr(term, "trade_allowed", True)),
        }

    def spec(self, symbol) -> dict:
        m = self.mt5
        s = m.symbol_info(symbol)
        if s is None:
            raise BrokerError(f"Symbole introuvable : {symbol}")
        if not s.visible:
            m.symbol_select(symbol, True)
        return {"contract": float(s.trade_contract_size), "vol_min": float(s.volume_min), "vol_step": float(s.volume_step), "vol_max": float(s.volume_max),
                "point": float(s.point), "digits": int(s.digits), "stops": float(s.trade_stops_level) * float(s.point), "filling": int(s.filling_mode)}

    def tick(self, symbol):
        t = self.mt5.symbol_info_tick(symbol)
        if t is None:
            raise BrokerError(f"Pas de cotation pour {symbol}")
        return float(t.bid), float(t.ask), int(t.time)

    def bars(self, symbol, tf_min, n, forming=False) -> pd.DataFrame:
        m = self.mt5
        rates = m.copy_rates_from_pos(symbol, getattr(m, self.TF[tf_min]), 0, n + 1)
        if rates is None or len(rates) < 3:
            raise BrokerError(f"Historique indisponible pour {symbol} : {m.last_error()}")
        df = pd.DataFrame(rates)
        df.index = pd.to_datetime(df["time"], unit="s", utc=True)
        df["volume"] = df["tick_volume"].astype(float)
        df = df[["open", "high", "low", "close", "volume"]].astype(float)
        return df if forming else df.iloc[:-1]                                         # la dernière bougie est en formation

    def loss_per_lot(self, symbol, side, entry, stop) -> float:
        m = self.mt5
        p = m.order_calc_profit(m.ORDER_TYPE_BUY if side == "buy" else m.ORDER_TYPE_SELL, symbol, 1.0, entry, stop)
        if p is None:
            raise BrokerError(f"Calcul du risque impossible : {m.last_error()}")
        return -float(p)

    def positions(self, symbol, magic) -> list:
        m = self.mt5
        out = []
        for p in m.positions_get(symbol=symbol) or ():
            if p.magic != magic:
                continue
            out.append({"ticket": int(p.ticket), "side": "buy" if p.type == m.POSITION_TYPE_BUY else "sell", "volume": float(p.volume), "open": float(p.price_open),
                        "sl": float(p.sl) or None, "tp": float(p.tp) or None, "profit": float(p.profit) + float(p.swap), "time": int(p.time), "comment": p.comment})
        return out

    def _filling(self, spec):
        m = self.mt5
        if spec["filling"] & 1:
            return m.ORDER_FILLING_FOK
        if spec["filling"] & 2:
            return m.ORDER_FILLING_IOC
        return m.ORDER_FILLING_RETURN

    def _send(self, req, symbol, price_side):
        m = self.mt5
        for attempt in range(3):
            if price_side:
                bid, ask, _ = self.tick(symbol)
                req["price"] = ask if price_side == "buy" else bid
            r = m.order_send(req)
            if r is None:
                return {"ok": False, "error": f"Ordre non envoyé : {m.last_error()}"}
            if r.retcode in self.DONE:
                return {"ok": True, "ticket": int(r.order), "price": float(r.price) or req.get("price"), "retcode": int(r.retcode)}
            if r.retcode not in self.RETRY:
                return {"ok": False, "error": f"Ordre refusé ({r.retcode}) : {r.comment}", "retcode": int(r.retcode)}
            time.sleep(0.2)
        return {"ok": False, "error": f"Ordre refusé après 3 essais ({r.retcode}) : {r.comment}", "retcode": int(r.retcode)}

    def open(self, symbol, side, volume, sl, tp, magic, comment="") -> dict:
        m = self.mt5
        if sl is None:
            return {"ok": False, "error": "Ordre sans stop refusé par le programme"}
        sp = self.spec(symbol)
        req = {"action": m.TRADE_ACTION_DEAL, "symbol": symbol, "volume": float(volume), "type": m.ORDER_TYPE_BUY if side == "buy" else m.ORDER_TYPE_SELL,
               "sl": round(sl, sp["digits"]), "tp": round(tp, sp["digits"]) if tp else 0.0, "deviation": 30, "magic": int(magic), "comment": comment[:27],
               "type_time": m.ORDER_TIME_GTC, "type_filling": self._filling(sp)}
        return self._send(req, symbol, side)

    def modify(self, ticket, symbol, sl, tp) -> dict:
        m = self.mt5
        sp = self.spec(symbol)
        req = {"action": m.TRADE_ACTION_SLTP, "position": int(ticket), "symbol": symbol, "sl": round(sl, sp["digits"]) if sl else 0.0, "tp": round(tp, sp["digits"]) if tp else 0.0}
        return self._send(req, symbol, None)

    def close(self, ticket, symbol, magic) -> dict:
        m = self.mt5
        ps = m.positions_get(ticket=int(ticket)) or ()
        if not ps:
            return {"ok": False, "error": "Position introuvable"}
        p = ps[0]
        side = "sell" if p.type == m.POSITION_TYPE_BUY else "buy"
        req = {"action": m.TRADE_ACTION_DEAL, "position": int(ticket), "symbol": symbol, "volume": float(p.volume), "type": m.ORDER_TYPE_SELL if side == "sell" else m.ORDER_TYPE_BUY,
               "deviation": 30, "magic": int(magic), "comment": "tpbot sortie", "type_time": m.ORDER_TIME_GTC, "type_filling": self._filling(self.spec(symbol))}
        return self._send(req, symbol, side)

    def closed_pnl(self, ticket):
        deals = self.mt5.history_deals_get(position=int(ticket))
        if not deals:
            return None
        return float(sum(d.profit + d.swap + d.commission + getattr(d, "fee", 0.0) for d in deals))


class SimBroker:
    """Courtier simulé qui rejoue un historique bougie par bougie. Aucun ordre réel."""
    name = "Simulation (rejeu d'historique)"

    def __init__(self, df: pd.DataFrame, start: int = 1200, balance: float = 5000.0, currency: str = "CAD", fx: float = 1.42,
                 contract: float = 100.0, spread: float = 0.30, is_demo: bool = True, leverage: int = 1000):
        self.df, self.i = df, start
        self.balance, self.currency, self.fx, self.contract, self.spread = balance, currency, fx, contract, spread
        self.is_demo, self.leverage = is_demo, leverage
        self.pos, self.closed, self.ticket = {}, {}, 1000
        self._tf = {}
        self.connected = True

    def _bid(self):
        return float(self.df.close.iloc[self.i - 1])

    def _pnl(self, p, price):
        return (price - p["open"] if p["side"] == "buy" else p["open"] - price) * p["volume"] * self.contract * self.fx

    def _exit(self, ticket, price):
        p = self.pos.pop(ticket)
        pnl = self._pnl(p, price)
        self.balance += pnl
        self.closed[ticket] = pnl

    def advance(self, k: int = 1) -> bool:
        for _ in range(k):
            if self.i >= len(self.df):
                return False
            b = self.df.iloc[self.i]
            for tk, p in list(self.pos.items()):
                if p["side"] == "buy":
                    if p["sl"] and b.low <= p["sl"]:
                        self._exit(tk, min(p["sl"], b.open))
                    elif p["tp"] and b.high >= p["tp"]:
                        self._exit(tk, p["tp"])
                else:
                    if p["sl"] and b.high + self.spread >= p["sl"]:
                        self._exit(tk, max(p["sl"], b.open + self.spread))
                    elif p["tp"] and b.low + self.spread <= p["tp"]:
                        self._exit(tk, p["tp"])
            self.i += 1
        return True

    def frame(self, tf_min) -> pd.DataFrame:
        """Historique complet à l'unité de temps demandée (pour précalculer les signaux du rejeu)."""
        self.bars("", tf_min, 1)
        return self._tf.get(tf_min, self.df)

    def close_connection(self):
        self.connected = False

    def account(self) -> dict:
        bid = self._bid()
        fl = sum(self._pnl(p, bid if p["side"] == "buy" else bid + self.spread) for p in self.pos.values())
        margin = sum(p["volume"] * self.contract * p["open"] / self.leverage * self.fx for p in self.pos.values())
        eq = self.balance + fl
        return {"login": 0, "server": "Simulation", "name": "Compte simulé", "currency": self.currency, "leverage": self.leverage, "balance": self.balance, "equity": eq,
                "margin": margin, "free": eq - margin, "level": eq / margin * 100 if margin else None, "is_demo": self.is_demo, "hedging": True, "trade_allowed": True}

    def spec(self, symbol) -> dict:
        return {"contract": self.contract, "vol_min": 0.01, "vol_step": 0.01, "vol_max": 50.0, "point": 0.01, "digits": 2, "stops": 0.0, "filling": 1}

    def tick(self, symbol):
        bid = self._bid()
        return bid, bid + self.spread, int(self.df.index[self.i - 1].timestamp()) + 900

    def bars(self, symbol, tf_min, n, forming=False) -> pd.DataFrame:
        base = int((self.df.index[1] - self.df.index[0]).total_seconds() // 60)
        if tf_min <= base:
            return self.df.iloc[max(0, self.i - n):self.i]
        if tf_min not in self._tf:
            agg = {"open": "first", "high": "max", "low": "min", "close": "last", "volume": "sum"}
            self._tf[tf_min] = self.df.resample(f"{tf_min}min", label="left", closed="left").agg(agg).dropna(subset=["close"])
        big = self._tf[tf_min]
        now = self.df.index[self.i - 1] + pd.Timedelta(minutes=base)
        k = big.index.searchsorted(now - pd.Timedelta(minutes=tf_min), side="right")      # barres dont la fin est passée
        return big.iloc[max(0, k - n):k]

    def loss_per_lot(self, symbol, side, entry, stop) -> float:
        return abs(entry - stop) * self.contract * self.fx

    def positions(self, symbol, magic) -> list:
        bid = self._bid()
        return [{"ticket": tk, "side": p["side"], "volume": p["volume"], "open": p["open"], "sl": p["sl"], "tp": p["tp"],
                 "profit": self._pnl(p, bid if p["side"] == "buy" else bid + self.spread), "time": p["time"], "comment": p["comment"]} for tk, p in self.pos.items()]

    def open(self, symbol, side, volume, sl, tp, magic, comment="") -> dict:
        if sl is None:
            return {"ok": False, "error": "Ordre sans stop refusé par le programme"}
        bid, ask, t = self.tick(symbol)
        self.ticket += 1
        price = ask if side == "buy" else bid
        self.pos[self.ticket] = {"side": side, "volume": float(volume), "open": price, "sl": sl, "tp": tp, "time": t, "comment": comment}
        return {"ok": True, "ticket": self.ticket, "price": price}

    def modify(self, ticket, symbol, sl, tp) -> dict:
        if ticket not in self.pos:
            return {"ok": False, "error": "Position introuvable"}
        self.pos[ticket].update(sl=sl, tp=tp)
        return {"ok": True}

    def close(self, ticket, symbol, magic) -> dict:
        if ticket not in self.pos:
            return {"ok": False, "error": "Position introuvable"}
        bid = self._bid()
        self._exit(ticket, bid if self.pos[ticket]["side"] == "buy" else bid + self.spread)
        return {"ok": True}

    def closed_pnl(self, ticket):
        return self.closed.get(ticket)
