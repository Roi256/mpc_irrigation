"""
Forecast providers. A forecast is what the controller believes about the next H steps:
    v_hat[0..H-1] = p_hat - e_hat   (forecast net water, mm per step)

Interface (every provider):
    f = Provider(weather, ...)          # weather = season DataFrame with 'rain', 'ET', 'net'
    v_hat = f.window(k, H)              # numpy array of length H, forecast made at step k

Phase A only has the perfect forecast. The noisy forecast generator (Phase B, step 5)
must keep the same interface so the simulator and controllers do not change.
"""
import numpy as np


class PerfectForecast:
    """v_hat = real future weather, i.e. forecast error w = 0."""

    def __init__(self, weather):
        self.net = weather["net"].to_numpy()

    def window(self, k, H):
        out = self.net[k:k + H]
        if len(out) < H:                       # end of season: repeat last value
            out = np.concatenate([out, np.full(H - len(out), out[-1] if len(out) else 0.0)])
        return out.copy()
