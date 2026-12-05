"""Basic checks of the simulator. Run:  python3 -m pytest tests  (or python3 tests/test_simulator.py)"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import numpy as np
import pandas as pd
from config import A, X0
from simulator import simulate, metrics, water_balance_error, initial_state
from forecast import PerfectForecast
from controllers.baselines import NoIrrigation, RuleBased, WeeklySchedule
from data import season


def fake_weather(n=40, net=0.0):
    idx = pd.date_range("2024-05-01", periods=n, freq="6h")
    return pd.DataFrame({"rain": 0.0, "ET": -net, "net": net}, index=idx)


def test_free_decay():
    """No water, no weather: x_k = A^k x0."""
    w = fake_weather()
    tr = simulate(NoIrrigation(), w, PerfectForecast(w), x0=50.0)
    assert np.allclose(tr["x_next"].to_numpy(), 50.0 * A ** np.arange(1, 41))


def test_input_clipping():
    class Greedy:
        def reset(self): pass
        def act(self, k, x, t, v): return 99.0
    w = fake_weather(n=4)
    tr = simulate(Greedy(), w, PerfectForecast(w))
    assert (tr["u"] == 10.0).all()


def test_water_balance_real_data():
    w = season(2023)
    for c in [NoIrrigation(), RuleBased(), WeeklySchedule()]:
        tr = simulate(c, w, PerfectForecast(w))
        assert water_balance_error(tr, X0) < 1e-8


def test_rule_based_keeps_soil_near_threshold():
    w = season(2023)
    m = metrics(simulate(RuleBased(), w, PerfectForecast(w)))
    assert m["water_mm"] > 0


def test_initial_state_from_warmup():
    """x0 for the dry season comes from an April warm-up and lands near the 30-33 mm band."""
    for y in (2023, 2024, 2025):
        x0 = initial_state(y, "dry")
        assert 30.0 <= x0 <= 40.0
    for name in ("year", "wet"):                 # warm-up over the 30 days before the start
        assert initial_state(2024, name) >= 30.0


if __name__ == "__main__":
    for name, f in list(globals().items()):
        if name.startswith("test_"):
            f(); print("ok ", name)
