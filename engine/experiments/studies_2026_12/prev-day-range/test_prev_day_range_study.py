import numpy as np, pandas as pd
from prev_day_range_study import path_state, open_state, wilson, hourly_table, add_prior

def test_states():
    assert path_state(5, 6, 4, 10, 1) == "stayed inside"
    assert path_state(11, 12, 4, 10, 1) == "broke high, holding above"
    assert path_state(9, 12, 4, 10, 1) == "broke high, back inside"
    assert path_state(0, 6, 0, 10, 1) == "broke low, holding below"
    assert path_state(5, 12, 0, 10, 1) == "broke both"
    assert open_state(10, 10, 1) == "inside"

def test_wilson():
    lo, hi = wilson(50, 100)
    assert abs(lo - .4038) < .001 and abs(hi - .5962) < .001

def _data(late):
    d = pd.DataFrame({"open": [5, 5.], "high": [10, 10.], "low": [1, 1.], "close": [5, 5.]},
                     index=pd.to_datetime(["2026-03-02 09:30", "2026-03-03 09:30"]).tz_localize("America/New_York"))
    ix = pd.date_range("2026-03-03 09:30", periods=7, freq="1h", tz="America/New_York")
    h = pd.DataFrame({"open": 5., "high": 6., "low": 4., "close": 5.}, index=ix)
    h.iloc[-1] = [5, late, 4, late]
    return h, d

def test_no_lookahead_and_no_prior_leak():
    a, b = (hourly_table(*_data(x)) for x in (6, 20))
    assert (a.state == b.state).all() and (a.state == "stayed inside").all()
    assert (b.rest == 3.0).all()
    assert list(a.t) == ["10:30", "11:30", "12:30", "13:30", "14:30"]
    _, d = _data(6)
    assert len(add_prior(d)) == 1
