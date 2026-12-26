"""Faux module MetaTrader5 pour tester MT5Broker sans terminal. Reproduit les noms et les formes de l'API officielle."""
from types import SimpleNamespace as NS
import numpy as np

TIMEFRAME_M1, TIMEFRAME_M5, TIMEFRAME_M15, TIMEFRAME_M30, TIMEFRAME_H1, TIMEFRAME_H4, TIMEFRAME_D1 = 1, 5, 15, 30, 16385, 16388, 16408
ACCOUNT_TRADE_MODE_DEMO, ACCOUNT_TRADE_MODE_CONTEST, ACCOUNT_TRADE_MODE_REAL = 0, 1, 2
ACCOUNT_MARGIN_MODE_RETAIL_HEDGING = 2
ORDER_TYPE_BUY, ORDER_TYPE_SELL = 0, 1
POSITION_TYPE_BUY, POSITION_TYPE_SELL = 0, 1
TRADE_ACTION_DEAL, TRADE_ACTION_SLTP = 1, 6
ORDER_TIME_GTC = 0
ORDER_FILLING_FOK, ORDER_FILLING_IOC, ORDER_FILLING_RETURN = 0, 1, 2


class Fake:
    def __init__(self):
        self.trade_mode, self.filling_mode, self.bid, self.spread = ACCOUNT_TRADE_MODE_DEMO, 2, 3600.00, 0.30
        self.balance, self.sent, self.positions, self.deals, self.retcodes, self.ticket, self.init_ok = 5000.0, [], {}, {}, [], 500, True

    def __getattr__(self, name):          # constantes du module
        return globals()[name]

    def initialize(self, **kw):
        self.init_kw = kw
        return self.init_ok

    def shutdown(self):
        return True

    def last_error(self):
        return (-6, "Authorization failed")

    def account_info(self):
        return NS(login=36792435, server="PUPrime-Demo", name="Test", currency="CAD", leverage=1000, balance=self.balance, equity=self.balance, margin=0.0,
                  margin_free=self.balance, margin_level=0.0, trade_mode=self.trade_mode, trade_allowed=True, margin_mode=ACCOUNT_MARGIN_MODE_RETAIL_HEDGING)

    def terminal_info(self):
        return NS(trade_allowed=True)

    def symbol_info(self, symbol):
        if symbol != "XAUUSD.s":
            return None
        return NS(visible=True, trade_contract_size=100.0, volume_min=0.01, volume_step=0.01, volume_max=50.0, point=0.01, digits=2, trade_stops_level=0, filling_mode=self.filling_mode)

    def symbol_select(self, symbol, on):
        return True

    def symbol_info_tick(self, symbol):
        return NS(bid=self.bid, ask=round(self.bid + self.spread, 2), time=1_800_000_000)

    def copy_rates_from_pos(self, symbol, tf, start, count):
        t = 1_800_000_000 - 900 * np.arange(count)[::-1]
        c = 3600 + np.cumsum(np.sin(np.arange(count) / 7.0))
        dt = np.dtype([("time", "i8"), ("open", "f8"), ("high", "f8"), ("low", "f8"), ("close", "f8"), ("tick_volume", "i8"), ("spread", "i4"), ("real_volume", "i8")])
        out = np.zeros(count, dt)
        out["time"], out["open"], out["high"], out["low"], out["close"], out["tick_volume"] = t, c - 0.2, c + 1, c - 1, c, 500
        return out

    def order_calc_profit(self, typ, symbol, volume, p_open, p_close):
        return (p_close - p_open if typ == ORDER_TYPE_BUY else p_open - p_close) * volume * 100.0 * 1.42

    def positions_get(self, symbol=None, ticket=None):
        ps = list(self.positions.values())
        return tuple(p for p in ps if ticket is None or p.ticket == ticket)

    def order_send(self, req):
        self.sent.append(dict(req))
        code = self.retcodes.pop(0) if self.retcodes else 10009
        if code != 10009:
            return NS(retcode=code, comment="Requote" if code == 10004 else "Invalid stops", order=0, price=0.0)
        if req["action"] == TRADE_ACTION_SLTP:
            p = self.positions[req["position"]]
            p.sl, p.tp = req["sl"], req["tp"]
            return NS(retcode=10009, comment="Done", order=0, price=0.0)
        if "position" in req:
            p = self.positions.pop(req["position"])
            pnl = (req["price"] - p.price_open if p.type == POSITION_TYPE_BUY else p.price_open - req["price"]) * p.volume * 142.0
            self.deals[p.ticket] = [NS(profit=0.0, swap=0.0, commission=0.0), NS(profit=pnl, swap=-1.0, commission=0.0)]
            return NS(retcode=10009, comment="Done", order=p.ticket + 1, price=req["price"])
        self.ticket += 1
        self.positions[self.ticket] = NS(ticket=self.ticket, magic=req["magic"], type=req["type"], volume=req["volume"], price_open=req["price"], sl=req["sl"], tp=req["tp"], profit=0.0, swap=0.0, time=1_800_000_000, comment=req["comment"])
        return NS(retcode=10009, comment="Done", order=self.ticket, price=req["price"])

    def history_deals_get(self, position=None):
        return tuple(self.deals.get(position, ()))
