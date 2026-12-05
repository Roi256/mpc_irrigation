"""
Grid-search tuning of the two classic controllers (Decision Log D-22).
Criterion (paper, Sec. VI-B): least total water with ZERO violations on the calibration season.
"""
import numpy as np
from simulator import simulate, metrics
from forecast import PerfectForecast
from controllers.baselines import RuleBased, WeeklySchedule


def grid(make_ctrl, p1_values, p2_values, weather, x0):
    """Run every (p1, p2) pair. Returns water[i, j] and viol_pct[i, j] (i over p1, j over p2)."""
    fc = PerfectForecast(weather)       # baselines ignore the forecast
    water = np.empty((len(p1_values), len(p2_values)))
    viol = np.empty_like(water)
    for i, p1 in enumerate(p1_values):
        for j, p2 in enumerate(p2_values):
            m = metrics(simulate(make_ctrl(p1, p2), weather, fc, x0=x0))
            water[i, j], viol[i, j] = m["water_mm"], m["viol_pct"]
    return water, viol


def best_safe(water, viol, p1_values, p2_values, robust=True):
    """
    Least-water pair among those with zero violations.
    robust=True also requires all 8 neighbouring grid pairs to be safe, so the choice is not
    an isolated lucky point on the edge of the safe region (Decision Log D-22).
    """
    safe = viol == 0
    if robust:
        from scipy.ndimage import minimum_filter
        safe = minimum_filter(safe.astype(int), size=3, mode="constant", cval=0) == 1
    w = np.where(safe, water, np.inf)
    i, j = np.unravel_index(np.argmin(w), w.shape)
    if not np.isfinite(w[i, j]):
        raise ValueError("no safe pair in the grid; widen it")
    return float(p1_values[i]), float(p2_values[j]), float(water[i, j])


RULE_GRID = {"delta": np.round(np.arange(30.0, 36.01, 0.25), 2),   # threshold [mm]
             "C": np.round(np.arange(0.5, 6.01, 0.25), 2)}          # amount per step [mm]
WEEKLY_GRID = {"a": np.round(np.arange(0.0, 0.2001, 0.005), 3),    # slope [-]
               "b": np.round(np.arange(0.0, 12.001, 0.1), 2)}      # offset [mm]


def make_rule(delta, C):
    return RuleBased(delta=delta, C=C)


def make_weekly(a, b):
    return WeeklySchedule(a=a, b=b)
