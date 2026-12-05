import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import numpy as np
from data import season, load_weather_6h
from forecast import NoisyForecast, PerfectForecast

W = load_weather_6h()


def test_level_zero_is_perfect():
    w = season(2023, "year", W)
    f, p = NoisyForecast(w, 0.0, seed=3), PerfectForecast(w)
    for k in (0, 100, len(w) - 3):
        assert np.allclose(f.window(k, 8), p.window(k, 8))


def test_same_seed_same_forecast_and_different_seed_differs():
    w = season(2024, "dry", W)
    a, b, c = NoisyForecast(w, 1, 7), NoisyForecast(w, 1, 7), NoisyForecast(w, 1, 8)
    assert np.array_equal(a.v_hat, b.v_hat)
    assert not np.array_equal(a.v_hat, c.v_hat)


def test_rain_never_negative_and_capped():
    f = NoisyForecast(season(2024, "year", W), 3.0, seed=1)
    assert (f.p_hat >= 0).all() and (f.p_hat <= 50).all() and (f.e_hat >= 0).all()


def test_error_grows_with_lead_and_level():
    """Checked on the ET part (smooth); rain errors come from a few events, so their spread is noisy."""
    w = season(2023, "dry", W)
    n = len(w)
    idx = np.minimum(np.arange(n)[:, None] + np.arange(8)[None, :], n - 1)
    et = w["ET"].to_numpy()[idx]
    s1 = np.sqrt(((NoisyForecast(w, 1, 0).e_hat - et) ** 2).mean(axis=0))
    s2 = np.sqrt(((NoisyForecast(w, 2, 0).e_hat - et) ** 2).mean(axis=0))
    assert (np.diff(s1) > 0).all() and (s2 > s1).all()


def test_level_one_et_error_close_to_target():
    """Level 1 ~ real ET forecasts: about 12 % RMSE at 48 h (Decision Log D-23)."""
    w = season(2023, "dry", W)
    f = NoisyForecast(w, 1, 0)
    n = len(w)
    idx = np.minimum(np.arange(n)[:, None] + np.arange(8)[None, :], n - 1)
    et = w["ET"].to_numpy()
    rel = np.sqrt(np.mean((f.e_hat - et[idx]) ** 2, axis=0)) / et.mean()
    assert 0.10 < rel[-1] < 0.15
