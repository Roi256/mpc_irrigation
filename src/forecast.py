"""
Forecast providers. A forecast is what the controller believes about the next H steps:
    v_hat[0..H-1] = p_hat - e_hat   (forecast net water, mm per step)
v_hat[i] is the forecast for step k+i, made at step k; its lead time is 6*(i+1) hours.

Interface (every provider):
    f = Provider(weather, ...)          # weather = season DataFrame (rain, ET, net, T, RA_mm_day, TD)
    v_hat = f.window(k, H)              # numpy array of length H, forecast made at step k

The forecast error is w = (p - p_hat) - (e - e_hat) = net_true - v_hat   (paper's w).
"""
import numpy as np
from config import HORIZON, DT_HOURS

GAMMA_C = 0.0023          # Hargreaves (same as preprocess.py)
P_MAX = 50.0              # max 6-h rain in a forecast [mm] (paper, Sec. VI-A)
WET_MM = 0.1              # a step is "wet" if real rain > 0.1 mm


def _pad(a, n):
    """Extend a 1-D array to length n by repeating its last value (end of season)."""
    return a if len(a) >= n else np.concatenate([a, np.full(n - len(a), a[-1])])


class PerfectForecast:
    """v_hat = real future weather, i.e. forecast error w = 0."""

    def __init__(self, weather):
        self.net = weather["net"].to_numpy()
        self.rain = weather["rain"].to_numpy()

    def rain_window(self, k, H):
        """Forecast rain for steps k..k+H-1 (used by the rain-aware robust MPC)."""
        out = self.rain[k:k + H]
        return np.concatenate([out, np.zeros(H - len(out))]) if len(out) < H else out.copy()

    def window(self, k, H):
        out = self.net[k:k + H]
        if len(out) < H:                       # end of season: repeat last value
            out = np.concatenate([out, np.full(H - len(out), out[-1] if len(out) else 0.0)])
        return out.copy()


# ------------------------------------------------------------------------------------------
# Noisy forecast generator (Phase B step 5, Decision Log D-23).
# Error sizes at level 1 = a typical real 1-2 day forecast. level 0 = perfect.
# Every size below is multiplied by `level` (probabilities are clipped to [0, 1]).
# ------------------------------------------------------------------------------------------
NOISE = {
    # temperature error std [°C] at lead h hours: sigma_T = T0 + T1 * h/48
    "T0": 1.0, "T1": 1.0,             # 1.1 °C at 6 h ... 2.0 °C at 48 h
    # extra relative ET error (radiation, cloud, wind, which Hargreaves does not see)
    "E0": 0.08, "E1": 0.04,           # 8.5 % at 6 h ... 12 % at 48 h
    "rho": 0.9,                       # correlation of errors between consecutive leads
    # rain: probability to MISS a wet step, grows with lead
    "miss0": 0.15, "miss1": 0.15,     # 0.16 at 6 h ... 0.30 at 48 h
    # rain amount error (log-normal, mean-preserving) std of log
    "amt0": 0.5, "amt1": 0.3,
    # false alarm: probability per dry step that lies within 48 h of a real wet step
    "fa0": 0.10, "fa1": 0.10,         # 0.11 at 6 h ... 0.20 at 48 h
    "fa_mean_mm": 2.0,                # false-alarm amount ~ exponential with this mean
    "fa_window": 8,                   # "unsettled weather" = within 8 steps of real rain
}


class NoisyForecast:
    """
    Synthetic 48-h forecasts = real weather + controlled error.
    All forecasts of the season are generated once at construction (same seed -> same forecasts).
    Forecasts issued at different steps have independent errors.
    """

    def __init__(self, weather, level=1.0, seed=0, H=HORIZON, noise=NOISE):
        self.level, self.seed, self.H = float(level), int(seed), H
        nz, L = noise, float(level)
        rng = np.random.default_rng(seed)
        n = len(weather)
        rain = weather["rain"].to_numpy()
        et = weather["ET"].to_numpy()
        T = weather["T"].to_numpy()
        ra = weather["RA_mm_day"].to_numpy()
        td = weather["TD"].to_numpy()
        self.net_true = weather["net"].to_numpy()

        # index matrix: row k = forecast issued at step k, column i = target step k+i
        idx = np.minimum(np.arange(n)[:, None] + np.arange(H)[None, :], n - 1)
        lead_h = DT_HOURS * (np.arange(H) + 1)            # 6, 12, ..., 48
        frac = lead_h / 48.0

        def corr_normal():
            """n x H standard normals, AR(1) along the horizon with correlation rho."""
            z = rng.standard_normal((n, H))
            out = np.empty_like(z)
            out[:, 0] = z[:, 0]
            r = nz["rho"]
            for i in range(1, H):
                out[:, i] = r * out[:, i - 1] + np.sqrt(1 - r * r) * z[:, i]
            return out

        # ---- evapotranspiration
        dT = L * (nz["T0"] + nz["T1"] * frac) * corr_normal()
        dE = L * (nz["E0"] + nz["E1"] * frac) * corr_normal()
        T_hat = T[idx] + dT
        et_hat = GAMMA_C * ra[idx] * np.sqrt(td[idx]) * (T_hat + 17.8) * DT_HOURS / 24
        et_hat = np.clip(et_hat * (1 + dE), 0.0, None)

        # ---- rain
        r_true = rain[idx]
        wet = r_true > WET_MM
        p_miss = np.clip(L * (nz["miss0"] + nz["miss1"] * frac), 0, 1)
        missed = rng.random((n, H)) < p_miss
        s = L * (nz["amt0"] + nz["amt1"] * frac)
        amount = r_true * np.exp(s * rng.standard_normal((n, H)) - 0.5 * s * s)
        p_hat = np.where(wet & ~missed, amount, 0.0)
        # false alarms only in "unsettled" weather: dry steps within fa_window steps of real rain
        wet_series = rain > WET_MM
        near = np.convolve(wet_series, np.ones(2 * nz["fa_window"] + 1), mode="same") > 0
        p_fa = np.clip(L * (nz["fa0"] + nz["fa1"] * frac), 0, 1)
        fa = (~wet) & near[idx] & (rng.random((n, H)) < p_fa)
        p_hat = np.where(fa, rng.exponential(nz["fa_mean_mm"], (n, H)), p_hat)
        p_hat = np.clip(p_hat, 0.0, P_MAX)

        if L == 0:                         # exact perfect forecast (no rounding noise)
            p_hat, et_hat = r_true.astype(float), et[idx].astype(float)
        self.p_hat, self.e_hat = p_hat, et_hat
        self.v_hat = p_hat - et_hat                       # n x H
        self.w = self.net_true[idx] - self.v_hat          # forecast error, n x H

    def window(self, k, H):
        assert H <= self.H
        return self.v_hat[k, :H].copy()

    def rain_window(self, k, H):
        """Forecast rain p_hat for steps k..k+H-1 (used by the rain-aware robust MPC)."""
        return self.p_hat[k, :H].copy()
