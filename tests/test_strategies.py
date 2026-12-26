import numpy as np
import pandas as pd
import pytest
from tpbot import data, strategies, econ


@pytest.mark.parametrize("name", sorted(strategies.REGISTRY))
def test_strategy_has_no_lookahead(name):
    """Modifier le futur ne doit rien changer aux signaux du passé."""
    df = data.synthetic(5000, seed=11, freq="15min")
    fn = strategies.REGISTRY[name]
    a = fn(df)
    df2 = df.copy()
    df2.iloc[4200:, :4] *= 1.2
    b = fn(df2)
    for x, y in zip(a, b):
        np.testing.assert_array_equal(np.asarray(x.iloc[:4190].fillna(False), bool), np.asarray(y.iloc[:4190].fillna(False), bool))
    assert a[0].index.equals(df.index)


def test_blackout_marks_bars_around_major_news():
    cal = pd.DataFrame({"t": pd.to_datetime(["2025-03-07 13:30", "2025-03-12 12:30"], utc=True), "currency": ["USD", "USD"], "impact": ["High", "High"], "event": ["NFP", "CPI"], "actual": "", "forecast": "", "previous": ""})
    idx = pd.date_range("2025-03-07 12:00", "2025-03-07 15:00", freq="15min", tz="UTC")
    b = econ.blackout(idx, cal, before_min=30, after_min=30)
    got = [t.strftime("%H:%M") for t, x in zip(idx, b) if x]
    assert got == ["13:00", "13:15", "13:30", "13:45", "14:00"]
    assert econ.state(cal, int(pd.Timestamp("2025-03-07 13:10", tz="UTC").timestamp()))["blocked"] is True
    st = econ.state(cal, int(pd.Timestamp("2025-03-08 10:00", tz="UTC").timestamp()))
    assert st["blocked"] is False and st["next"]["event"] == "CPI"
