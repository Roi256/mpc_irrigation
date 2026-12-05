"""
Phase B step 5 check: how big the synthetic forecast errors are, by lead time and level.
Output: figures/forecast_errors.png, results/forecast_errors.csv
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from config import DEFAULT_SEASON, FIG, RESULTS, CALIB_YEAR
from data import load_weather_6h, season
from forecast import NoisyForecast

SEASON = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_SEASON
SFX = f"_{SEASON}"
SEASON_TXT = {"year": "whole year", "wet": "rainy season (Nov–Apr)", "dry": "May–Oct"}[SEASON]
W = load_weather_6h()
w = season(CALIB_YEAR, SEASON, W)
lead = 6 * np.arange(1, 9)
levels = [0.5, 1.0, 2.0]
colors = ["#9ecae1", "#3182bd", "#08306b"]          # one hue, light -> dark = level
rows = []
fig, axes = plt.subplots(1, 2, figsize=(12, 4.3))
for L, col in zip(levels, colors):
    f = NoisyForecast(w, L, seed=0)
    acc = -np.cumsum(f.w, axis=1)                      # accumulated "drier than planned" [mm]
    rmse = np.sqrt((f.w ** 2).mean(axis=0))
    n = len(w)
    idx = np.minimum(np.arange(n)[:, None] + np.arange(8)[None, :], n - 1)
    et = w["ET"].to_numpy()
    et_rel = 100 * np.sqrt(((f.e_hat - et[idx]) ** 2).mean(axis=0)) / et.mean()
    p50, p05, p95 = (np.percentile(acc, q, axis=0) for q in (50, 5, 95))
    axes[0].plot(lead, et_rel, marker="o", color=col, lw=2, label=f"level {L:g}")
    axes[1].fill_between(lead, p05, p95, color=col, alpha=0.35, lw=0)
    axes[1].plot(lead, p95, color=col, lw=2, label=f"level {L:g}: 95th percentile")
    for i, h in enumerate(lead):
        rows.append({"level": L, "lead_h": h, "rmse_w_mm": rmse[i], "et_rel_rmse_pct": et_rel[i],
                     "acc_drier_p95_mm": p95[i], "acc_drier_p05_mm": p05[i]})
axes[0].set_xlabel("Lead time [h]")
axes[0].axhline(12, color="#888888", ls="--", lw=1)
axes[0].text(6, 12.6, "real ET forecasts 1 day ahead: 0.7 mm/day ≈ 12 % of summer ET", fontsize=9, color="#555555")
axes[0].set_ylabel("Evapotranspiration forecast error [% RMSE]")
axes[0].set_title(f"Evapotranspiration forecast error, {SEASON_TXT} {CALIB_YEAR}")
axes[0].legend(frameon=False)
axes[1].axhline(0, color="#888888", lw=0.8)
axes[1].set_xlabel("Lead time [h]")
axes[1].set_ylabel("Accumulated drier-than-planned [mm]")
axes[1].set_title("5–95 % band of accumulated error (open loop)")
axes[1].legend(frameon=False, loc="upper left")
for a in axes:
    a.set_xticks(lead)
    for s in ["top", "right"]:
        a.spines[s].set_visible(False)
fig.tight_layout()
fig.savefig(FIG / f"forecast_errors{SFX}.png", dpi=150)
df = pd.DataFrame(rows)
df.to_csv(RESULTS / f"forecast_errors{SFX}.csv", index=False, float_format="%.3f")
print(df.round(2).pivot(index="lead_h", columns="level", values="acc_drier_p95_mm"))
