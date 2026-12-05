import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import numpy as np
import cvxpy as cp
from config import A, X_MIN, U_MAX
from data import season, load_weather_6h
from simulator import simulate, metrics, initial_state
from forecast import NoisyForecast
from controllers.mpc import CEMPC, RobustMPC

W = load_weather_6h()


def test_cempc_perfect_forecast_is_safe_and_near_minimum_water():
    """With a perfect forecast CEMPC never goes below 30 mm and uses at most 1.5 % more water
    than the best possible schedule (whole-season LP with perfect knowledge)."""
    w = season(2023, "dry", W)
    x0 = initial_state(2023, "dry", W)
    c = CEMPC()
    m = metrics(simulate(c, w, NoisyForecast(w, 0.0), x0=x0))
    d = w["net"].to_numpy()
    n = len(d)
    u, x = cp.Variable(n), cp.Variable(n + 1)
    cp.Problem(cp.Minimize(cp.sum(u)), [x[0] == x0, x[1:] == A * x[:-1] + u + d,
                                        x[1:] >= X_MIN, u >= 0, u <= U_MAX]).solve(solver="HIGHS")
    assert m["viol_steps"] == 0 and c.n_fallback == 0
    assert m["water_mm"] <= 1.015 * u.value.sum()


def test_robust_plan_respects_margin():
    margin = np.linspace(0.5, 3.0, 8)
    c = RobustMPC(margin)
    c.act(0, 32.0, None, np.full(8, -1.5))
    x = c.x.value
    assert np.all(x[1:] >= X_MIN + margin - 1e-6)
