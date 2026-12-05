"""
Safety margin m_k for the robust MPC (Decision Log D-06, D-24).

Along one forecast made at step t, with the plan's u applied, the real state minus the
predicted state after k steps is
    e_k = sum_{i=0}^{k-1} A^(k-1-i) * w_i          (w = net_true - v_hat, the forecast error)
It does not depend on u, so it can be computed straight from the forecasts.
"Drier than planned" = -e_k. The margin is its q-th percentile (q = 95) over all forecasts
of the calibration season, for each k = 1..H (negative values clipped to 0).
"""
import numpy as np
from config import A, HORIZON
from forecast import NoisyForecast

CALIB_SEEDS = range(10)           # seeds used to compute m_k (calibration year)
TEST_SEED_OFFSET = 100            # test runs use seeds 100, 101, ... (never the calibration ones)


def accumulated_error(w, A=A):
    """w: (n, H) forecast errors -> e: (n, H), e[:, k-1] = e_k."""
    n, H = w.shape
    e = np.empty_like(w)
    acc = np.zeros(n)
    for k in range(H):
        acc = A * acc + w[:, k]
        e[:, k] = acc
    return e


def compute_margin(weather, level, seeds=CALIB_SEEDS, q=95.0, H=HORIZON):
    """m_k, k = 1..H, from forecasts of `weather` at forecast-error `level`, pooled over seeds."""
    if level == 0:
        return np.zeros(H)
    drier = np.vstack([-accumulated_error(NoisyForecast(weather, level, s, H=H).w) for s in seeds])
    return np.clip(np.percentile(drier, q, axis=0), 0.0, None)


def compute_margin_rain_aware(weather, level, seeds=CALIB_SEEDS, q=95.0, H=HORIZON, wet_mm=0.1):
    """
    (m_rain, m_dry): the same percentile, computed separately for forecasts that contain rain
    in the horizon (any step > wet_mm) and for forecasts that do not (Decision Log D-32).
    """
    if level == 0:
        return np.zeros(H), np.zeros(H)
    rain, dry = [], []
    for s in seeds:
        f = NoisyForecast(weather, level, s, H=H)
        drier = -accumulated_error(f.w)
        rainy = (f.p_hat > wet_mm).any(axis=1)
        rain.append(drier[rainy])
        dry.append(drier[~rainy])
    pick = lambda parts: (np.clip(np.percentile(np.vstack(parts), q, axis=0), 0.0, None)
                          if sum(len(p) for p in parts) else np.zeros(H))
    return pick(rain), pick(dry)
