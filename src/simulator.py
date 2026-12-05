"""
Closed-loop simulator for the soil-water model (paper eq. 1):

    x_{k+1} = A x_k + u_k + d_k,      A = 1 - c,   d_k = p_k - e_k (REAL weather)

At every step k the controller gets the measured state x_k, the step index and time,
and a forecast window v_hat (from a forecast provider). It returns u_k. The simulator
clips u_k to [0, U_MAX] (physical limit) and applies the REAL weather, not the forecast.

Controller interface:
    ctrl.reset()                                     # called once at the start of a run
    u = ctrl.act(k, x, time, forecast_window)        # forecast_window: np.array, length H
"""
import numpy as np
import pandas as pd
from config import A, C_LOSS, X_MIN, U_MAX, HORIZON, X0, NIGHT_BLOCKS


def simulate(ctrl, weather, forecaster, x0=X0, horizon=HORIZON):
    n = len(weather)
    d = weather["net"].to_numpy()
    x = np.empty(n + 1)
    u = np.empty(n)
    x[0] = x0
    ctrl.reset()
    if hasattr(ctrl, "bind_forecast"):       # rain-aware robust MPC reads forecast rain
        ctrl.bind_forecast(forecaster)
    times = weather.index
    for k in range(n):
        v_hat = forecaster.window(k, horizon)
        u[k] = float(np.clip(ctrl.act(k, x[k], times[k], v_hat), 0.0, U_MAX))
        x[k + 1] = A * x[k] + u[k] + d[k]
    traj = pd.DataFrame({"x": x[:-1], "u": u, "d": d, "x_next": x[1:]}, index=times)
    return traj


def metrics(traj, x_min=X_MIN):
    """Evaluation numbers used in every results table (Decision Log D-13)."""
    x_next = traj["x_next"]
    below = x_next < x_min - 1e-6          # 1e-6 mm: ignore solver round-off
    night = traj.index.hour.isin(NIGHT_BLOCKS)
    total_u = traj["u"].sum()
    return {
        "water_mm": total_u,                                   # total irrigation
        "viol_pct": 100.0 * below.mean(),                      # % of steps that end below x_min
        "viol_steps": int(below.sum()),
        "worst_deficit_mm": float(max(0.0, (x_min - x_next).max())),
        "drain_loss_mm": float((C_LOSS * traj["x"]).sum()),    # water lost to drainage, sum c*x_k
        "night_share_pct": 100.0 * traj.loc[night, "u"].sum() / total_u if total_u > 0 else np.nan,
        "irrig_events": int((traj["u"] > 1e-6).sum()),
        "mean_x_mm": float(traj["x"].mean()),
    }


def water_balance_error(traj, x0):
    """Check: final state equals x0 decayed plus all inputs decayed (should be ~0)."""
    n = len(traj)
    powers = A ** np.arange(n - 1, -1, -1)
    x_end = A ** n * x0 + np.sum(powers * (traj["u"].to_numpy() + traj["d"].to_numpy()))
    return abs(x_end - traj["x_next"].iloc[-1])


def initial_state(year, season_name="dry", weather=None):
    """
    x0 for a season (Decision Log D-12).
    Dry season: run the simple rule (paper parameters delta=33, C=3) over April of the same
    year, starting from WARMUP_X_START, with the real weather, and return x on 1 May 00:00.
    Other seasons: no earlier data for 2023, so the fixed fallback X0 is used.
    """
    from config import SEASONS, WARMUP_START, WARMUP_X_START
    from data import load_weather_6h
    from forecast import PerfectForecast
    from controllers.baselines import RuleBased
    if season_name != "dry":
        return X0
    w = load_weather_6h() if weather is None else weather
    start = SEASONS[season_name][0]
    warm = w.loc[f"{year}-{WARMUP_START} 00:00":f"{year}-{start} 00:00"].iloc[:-1]
    tr = simulate(RuleBased(33.0, 3.0), warm, PerfectForecast(warm), x0=WARMUP_X_START)
    return float(tr["x_next"].iloc[-1])
