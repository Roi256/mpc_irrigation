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


def test_accumulated_error_matches_direct_sum():
    from margin import accumulated_error
    rng = np.random.default_rng(0)
    w = rng.normal(size=(5, 8))
    e = accumulated_error(w)
    for k in range(1, 9):
        direct = sum(A ** (k - 1 - i) * w[:, i] for i in range(k))
        assert np.allclose(e[:, k - 1], direct)


def test_margin_zero_for_perfect_forecast_and_grows_with_lead():
    from margin import compute_margin
    w = season(2023, "dry", W)
    assert np.all(compute_margin(w, 0.0) == 0)
    m = compute_margin(w, 1.0, seeds=range(3))
    assert np.all(np.diff(m) > 0)


def test_rain_aware_margin_and_switching():
    from margin import compute_margin_rain_aware
    from controllers.mpc import RainAwareRobustMPC
    w = season(2023, "year", W)
    m_rain, m_dry = compute_margin_rain_aware(w, 1.0, seeds=range(2))
    assert np.all(m_rain >= m_dry)
    c = RainAwareRobustMPC(m_rain, m_dry)
    fc = NoisyForecast(w, 1.0, 0)
    tr = simulate(c, w, fc, x0=40.0)
    assert 0 < c.n_rainy < len(w)                    # both margins were used
