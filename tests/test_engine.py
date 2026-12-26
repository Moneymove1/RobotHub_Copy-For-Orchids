import numpy as np
import pandas as pd
import pytest
from tpbot import data, signals, engine, indicators as ind
from tpbot.config import Config
from tpbot.backtest import backtest, metrics


def bars(rows, start="2025-01-06 00:00", freq="15min"):
    idx = pd.date_range(start, periods=len(rows), freq=freq, tz="UTC")
    return pd.DataFrame(rows, columns=["open", "high", "low", "close"], index=idx).assign(volume=1.0)


def sig(n, at, side="long"):
    a, b = np.zeros(n, bool), np.zeros(n, bool)
    (a if side == "long" else b)[at] = True
    return a, b


CFG = Config(start_equity=10000, risk_pct=1.0, atr_stop=1.0, t1_r=1.0, t2_r=2.0, t1_frac=0.5, max_leverage=100, size_step=0.01, min_size=0.01, cooldown_bars=0)


def test_stop_loses_exactly_one_percent():
    df = bars([[100, 100, 100, 100], [100, 100.5, 97, 98], [98, 98, 98, 98]])
    r = engine.run(df, np.full(3, 2.0), *sig(3, 0), CFG)   # stop à 98, taille = 100 $ / 2 = 50 unités
    tr = r.trades.iloc[0]
    assert tr.units == 50 and tr.reason == "stop"
    assert tr.pnl == pytest.approx(-100.0) and tr.r == pytest.approx(-1.0)
    assert r.equity.iloc[-1] == pytest.approx(9900.0)


def test_both_targets_give_one_and_a_half_r():
    df = bars([[100, 100, 100, 100], [100, 102.5, 99.5, 102], [102, 104.5, 101, 104], [104, 104, 104, 104]])
    r = engine.run(df, np.full(4, 2.0), *sig(4, 0), CFG)   # cible1 102 (moitié), cible2 104
    tr = r.trades.iloc[0]
    assert tr.reason == "cible1+cible2"
    assert tr.pnl == pytest.approx(25 * 2 + 25 * 4) and tr.r == pytest.approx(1.5)


def test_stop_counts_first_when_bar_touches_stop_and_target():
    df = bars([[100, 100, 100, 100], [100, 105, 97, 104], [104, 104, 104, 104]])
    r = engine.run(df, np.full(3, 2.0), *sig(3, 0), CFG)
    assert r.trades.iloc[0].reason == "stop" and r.trades.iloc[0].pnl == pytest.approx(-100.0)


def test_breakeven_after_first_target():
    df = bars([[100, 100, 100, 100], [100, 102.5, 99.5, 102], [102, 102, 99, 99.5], [99.5, 99.5, 99.5, 99.5]])
    r = engine.run(df, np.full(4, 2.0), *sig(4, 0), CFG)
    tr = r.trades.iloc[0]
    assert tr.reason == "cible1+seuil" and tr.pnl == pytest.approx(50.0)


def test_gap_through_stop_fills_at_open():
    df = bars([[100, 100, 100, 100], [100, 100.5, 99, 100], [95, 95.5, 94, 95], [95, 95, 95, 95]])
    r = engine.run(df, np.full(4, 2.0), *sig(4, 0), CFG)
    assert r.trades.iloc[0].exit == pytest.approx(95.0) and r.trades.iloc[0].pnl == pytest.approx(-250.0)


def test_short_is_symmetric_and_costs_reduce_pnl():
    df = bars([[100, 100, 100, 100], [100, 100.5, 95.5, 96], [96, 96, 96, 96]])
    free = engine.run(df, np.full(3, 2.0), *sig(3, 0, "short"), CFG)
    assert free.trades.iloc[0].pnl == pytest.approx(25 * 2 + 25 * 4)
    import dataclasses
    paid = engine.run(df, np.full(3, 2.0), *sig(3, 0, "short"), dataclasses.replace(CFG, spread=0.4, slippage=0.05, commission_bps=1.0))
    assert paid.trades.iloc[0].pnl == pytest.approx(25 * 1.8 + 25 * 3.8 - (99.75 * 50 + 97.95 * 25 + 95.95 * 25) * 1e-4)


def test_leverage_cap_limits_size():
    import dataclasses
    df = bars([[100, 100, 100, 100], [100, 100.01, 99.99, 100], [100, 100, 100, 100]])
    r = engine.run(df, np.full(3, 0.02), *sig(3, 0), dataclasses.replace(CFG, max_leverage=2, max_bars=1))
    assert r.trades.iloc[0].units == pytest.approx(200.0)      # 10 000 $ x 2 / 100 $, au lieu de 5 000 unités


def test_daily_loss_limit_blocks_new_entries():
    import dataclasses
    rows = [[100, 100, 100, 100]]
    for _ in range(6):
        rows += [[100, 100.2, 97, 98], [100, 100, 100, 100]]
    df = bars(rows)
    ls = np.zeros(len(df), bool); ls[0::2] = True
    r = engine.run(df, np.full(len(df), 2.0), ls, np.zeros(len(df), bool), dataclasses.replace(CFG, daily_loss_pct=1.9))
    assert len(r.trades) == 2 and r.skipped["perte_jour"] >= 1


def test_kill_switch_stops_everything():
    import dataclasses
    rows = [[100, 100, 100, 100]]
    for _ in range(40):
        rows += [[100, 100.2, 97, 98], [100, 100, 100, 100]]
    df = bars(rows, freq="1D")
    ls = np.zeros(len(df), bool); ls[0::2] = True
    r = engine.run(df, np.full(len(df), 2.0), ls, np.zeros(len(df), bool), dataclasses.replace(CFG, max_dd_pct=5.0, daily_loss_pct=50))
    assert r.killed_at is not None and len(r.trades) <= 6
    assert r.equity.iloc[-1] >= 10000 * 0.94


def test_indicators_are_sane():
    df = data.synthetic(3000, seed=3)
    r = ind.rsi(df.close).dropna()
    assert r.between(0, 100).all()
    assert (ind.atr(df.high, df.low, df.close).dropna() > 0).all()
    a, p, m = ind.adx(df.high, df.low, df.close)
    assert a.dropna().between(0, 100).all()


def test_no_lookahead_in_signals():
    """Modifier le futur ne doit rien changer aux scores du passé."""
    cfg = Config()
    df = data.synthetic(6000, seed=5)
    cut = 5000
    s1 = signals.scores(df, signals.features(df, cfg), cfg)
    df2 = df.copy()
    df2.iloc[cut:, :4] *= 1.25
    s2 = signals.scores(df2, signals.features(df2, cfg), cfg)
    pd.testing.assert_frame_equal(s1.iloc[:cut - 1], s2.iloc[:cut - 1])
    assert s1.long_sig.sum() + s1.short_sig.sum() > 0


def test_random_walk_has_no_edge_after_costs():
    """Sur un marché sans tendance exploitable, la stratégie ne doit pas gagner d'argent une fois les frais comptés."""
    cfg = Config(spread=0.6, slippage=0.1, size_step=0.01, min_size=0.01)
    rs = []
    for seed in range(6):
        res, _, _ = backtest(data.synthetic(12000, seed=seed), cfg)
        rs += list(res.trades.r.values)
    assert len(rs) > 100 and np.mean(rs) < 0.15


def test_loader_reads_mt5_export(tmp_path):
    p = tmp_path / "XAUUSD_M15.csv"
    p.write_text("<DATE>\t<TIME>\t<OPEN>\t<HIGH>\t<LOW>\t<CLOSE>\t<TICKVOL>\t<VOL>\t<SPREAD>\n2026.11.23\t01:00:00\t3570.1\t3575.2\t3569.0\t3574.4\t812\t0\t32\n2026.11.23\t01:15:00\t3574.4\t3580.0\t3573.1\t3579.9\t950\t0\t30\n")
    df = data.load(p)
    assert len(df) == 2 and df.volume.iloc[1] == 950 and df.close.iloc[0] == 3574.4
