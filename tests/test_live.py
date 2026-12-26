import dataclasses
import numpy as np
import pandas as pd
import pytest
from tpbot import data
from tpbot.broker import MT5Broker, SimBroker, BrokerError
from tpbot.config import Config
from tpbot.trader import Trader, LiveConfig
from tests.fake_mt5 import Fake

EASY = Config(threshold=0, opp_max=100, vol_rank_max=1.0, cooldown_bars=0, max_bars=10_000, max_leverage=100)   # signal à chaque bougie : sert à tester l'exécution


def sim(seed=4, **kw):
    df = data.synthetic(4000, seed=seed, start=3600.0)
    return SimBroker(df, start=1500, balance=5000.0, **kw)


def run(tr, broker, n):
    snap = None
    for _ in range(n):
        if not broker.advance(1):
            break
        snap = tr.step()
    return snap


# ---------- connexion MT5 (module simulé)
def test_mt5_connect_reads_account_and_detects_demo_vs_real():
    f = Fake()
    b = MT5Broker(mt5=f)
    a = b.connect("36792435", "secret", "PUPrime-Demo")
    assert f.init_kw == {"login": 36792435, "password": "secret", "server": "PUPrime-Demo"}
    assert a["is_demo"] and a["currency"] == "CAD" and a["hedging"]
    f.trade_mode = f.ACCOUNT_TRADE_MODE_REAL
    assert b.account()["is_demo"] is False


def test_mt5_connect_failure_is_reported():
    f = Fake(); f.init_ok = False
    with pytest.raises(BrokerError, match="refusée"):
        MT5Broker(mt5=f).connect(1, "x", "PUPrime-Live")


def test_mt5_order_carries_stop_target_and_correct_filling():
    f = Fake()
    b = MT5Broker(mt5=f)
    r = b.open("XAUUSD.s", "buy", 0.03, 3594.123, 3610.987, 2606001, "tpbot cible1")
    req = f.sent[-1]
    assert r["ok"] and req["action"] == f.TRADE_ACTION_DEAL and req["type"] == f.ORDER_TYPE_BUY
    assert req["price"] == 3600.30 and req["sl"] == 3594.12 and req["tp"] == 3610.99 and req["volume"] == 0.03
    assert req["type_filling"] == f.ORDER_FILLING_IOC and req["magic"] == 2606001 and req["deviation"] == 30
    f.filling_mode = 1
    b.open("XAUUSD.s", "sell", 0.01, 3606.0, 3590.0, 2606001)
    assert f.sent[-1]["type_filling"] == f.ORDER_FILLING_FOK and f.sent[-1]["price"] == 3600.00


def test_mt5_refuses_order_without_stop_and_reports_rejection():
    f = Fake()
    b = MT5Broker(mt5=f)
    assert b.open("XAUUSD.s", "buy", 0.01, None, 3610.0, 1)["ok"] is False and not f.sent
    f.retcodes = [10016]
    r = b.open("XAUUSD.s", "buy", 0.01, 3590.0, 3610.0, 1)
    assert r["ok"] is False and "10016" in r["error"] and len(f.sent) == 1          # pas de nouvel essai sur un refus


def test_mt5_retries_only_on_requote_then_succeeds():
    f = Fake(); f.retcodes = [10004]
    r = MT5Broker(mt5=f).open("XAUUSD.s", "buy", 0.01, 3590.0, 3610.0, 1)
    assert r["ok"] and len(f.sent) == 2 and len(f.positions) == 1


def test_mt5_close_modify_and_realised_pnl():
    f = Fake()
    b = MT5Broker(mt5=f)
    tk = b.open("XAUUSD.s", "buy", 0.02, 3590.0, 3620.0, 7)["ticket"]
    assert b.modify(tk, "XAUUSD.s", 3600.30, 3620.0)["ok"] and f.sent[-1] == {"action": f.TRADE_ACTION_SLTP, "position": tk, "symbol": "XAUUSD.s", "sl": 3600.30, "tp": 3620.0}
    f.bid = 3605.30
    assert b.close(tk, "XAUUSD.s", 7)["ok"] and f.sent[-1]["position"] == tk and f.sent[-1]["type"] == f.ORDER_TYPE_SELL
    assert b.closed_pnl(tk) == pytest.approx(5.0 * 0.02 * 142.0 - 1.0)             # profit + swap
    assert b.positions("XAUUSD.s", 7) == []


def test_mt5_bars_drop_the_forming_candle_and_risk_is_in_account_currency():
    b = MT5Broker(mt5=Fake())
    df = b.bars("XAUUSD.s", 15, 300)
    assert len(df) == 300 and list(df.columns) == ["open", "high", "low", "close", "volume"]
    assert b.loss_per_lot("XAUUSD.s", "buy", 3600.0, 3595.0) == pytest.approx(5 * 100 * 1.42)


# ---------- boucle de trading
def test_observation_mode_never_sends_orders():
    b = sim()
    tr = Trader(b, EASY, LiveConfig(mode="observation"))
    snap = run(tr, b, 60)
    assert not b.pos and not b.closed and snap["can_trade"] is False and snap["analysis"]["long"]["total"] >= 0


def test_real_account_is_locked_until_unlocked_by_hand():
    b = sim(is_demo=False)
    tr = Trader(b, EASY, LiveConfig(mode="auto"))
    snap = run(tr, b, 60)
    assert not b.pos and not b.closed and "verrouillé" in snap["blocked_reason"]
    tr2 = Trader(sim(is_demo=False), EASY, LiveConfig(mode="auto", live_unlocked=True))
    run(tr2, tr2.b, 5)
    assert tr2.b.pos


def test_entry_opens_two_legs_with_stops_and_risks_one_percent():
    b = sim()
    tr = Trader(b, EASY, LiveConfig(mode="auto"))
    run(tr, b, 1)
    legs = list(b.pos.values())
    assert len(legs) == 2 and all(p["sl"] for p in legs) and legs[0]["tp"] != legs[1]["tp"]
    risk = sum(abs(p["open"] - p["sl"]) * p["volume"] * 100 * 1.42 for p in legs)
    assert 35 <= risk <= 50.01                                                     # 1 % de 5 000, arrondi au pas de lot inférieur
    assert len({p["side"] for p in legs}) == 1


def test_one_operation_at_a_time_and_daily_limits_hold():
    b = sim()
    tr = Trader(b, dataclasses.replace(EASY, max_trades_day=3), LiveConfig(mode="auto"))
    days = {}
    for _ in range(900):
        if not b.advance(1):
            break
        snap = tr.step()
        assert len(b.pos) <= 2 and len(snap["groups"]) <= 1
        days[tr.s["day"]] = tr.s["day_trades"]
    assert max(days.values()) <= 3 and len(tr.s["trades"]) > 5


def test_stop_moves_to_breakeven_after_first_target():
    b = sim(seed=9)
    tr = Trader(b, EASY, LiveConfig(mode="auto"))
    moved = False
    for _ in range(1500):
        if not b.advance(1):
            break
        tr.step()
        for tk, leg in tr.s["legs"].items():
            if leg["be"]:
                g = tr.s["groups"][leg["gid"]]
                assert b.pos[int(tk)]["sl"] == pytest.approx(g["entry"])
                moved = True
    assert moved


def test_kill_switch_closes_everything_and_stays_off_until_rearmed():
    b = sim(seed=2)
    tr = Trader(b, dataclasses.replace(EASY, max_dd_pct=1.5, risk_pct=1.0), LiveConfig(mode="auto"))
    snap = run(tr, b, 1500)
    assert snap["killed"] and not b.pos
    n = len(b.closed)
    run(tr, b, 200)
    assert len(b.closed) == n and not b.pos
    tr.rearm()
    assert tr.s["killed"] is False


def test_unknown_position_suspends_entries():
    b = sim()
    tr = Trader(b, EASY, LiveConfig(mode="auto"))
    b.open("XAUUSD.s", "buy", 0.5, 3000.0, None, 2606001, "manuel")
    run(tr, b, 3)
    assert tr.live.mode == "observation" and len(b.pos) == 1


def test_wide_spread_blocks_entry_but_not_management():
    b = sim(spread=2.0)
    tr = Trader(b, EASY, LiveConfig(mode="auto", max_spread=0.6))
    run(tr, b, 30)
    assert not b.pos and any("écart" in j["msg"] for j in tr.journal)


def test_state_survives_restart(tmp_path):
    b = sim()
    tr = Trader(b, EASY, LiveConfig(mode="auto"), store=tmp_path)
    run(tr, b, 3)
    legs = dict(tr.s["legs"])
    tr2 = Trader(b, EASY, LiveConfig(mode="auto"), store=tmp_path)
    assert tr2.s["legs"] == legs and (tmp_path / "journal.jsonl").exists()
    run(tr2, b, 2)
    assert len(b.pos) <= 2
