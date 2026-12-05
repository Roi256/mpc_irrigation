"""
Phase B step 7: robust MPC. m_k from May-Oct 2023 forecasts (level 1, seeds 0-9);
CEMPC vs robust MPC on 2024 and 2025 with test seeds 100-104.
Output: results/margin_level1.csv, results/rmpc_check.csv, figures/rmpc_margin.png
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from config import DEFAULT_SEASON, TUNED, RESULTS, FIG, X_MIN, CALIB_YEAR, TEST_YEARS
from data import load_weather_6h, season
from simulator import simulate, metrics, initial_state
from forecast import NoisyForecast
from margin import compute_margin, compute_margin_rain_aware, TEST_SEED_OFFSET
from controllers.mpc import CEMPC, RobustMPC, RainAwareRobustMPC

LEVEL = 1.0
SEASON = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_SEASON   # "year" (main) or "dry" (May-Oct)
SFX = f"_{SEASON}"
SEASON_TXT = {"year": "whole year", "wet": "rainy season (Nov–Apr)", "dry": "May–Oct"}[SEASON]
W = load_weather_6h()
m = compute_margin(season(CALIB_YEAR, SEASON, W), LEVEL)
m_rain, m_dry = compute_margin_rain_aware(season(CALIB_YEAR, SEASON, W), LEVEL)
pd.DataFrame({"k": np.arange(1, 9), "lead_h": 6 * np.arange(1, 9), "m_k_mm": m,
              "m_rain_mm": m_rain, "m_dry_mm": m_dry}).to_csv(
    RESULTS / f"margin_level1{SFX}.csv", index=False, float_format="%.3f")
print("m_k [mm]:", np.round(m, 2))
print("rain-aware m_rain / m_dry [mm]:", np.round(m_rain, 2), np.round(m_dry, 2))

rows, keep = [], {}
for year in TEST_YEARS:
    w = season(year, SEASON, W)
    x0 = initial_state(year, SEASON, W)
    for s in range(5):
        seed = TEST_SEED_OFFSET + s
        for name, make in [("cempc", CEMPC), ("rmpc", lambda: RainAwareRobustMPC(m_rain, m_dry)),
                           ("rmpc_fixed", lambda: RobustMPC(m))]:
            c = make()
            tr = simulate(c, w, NoisyForecast(w, LEVEL, seed), x0=x0)
            rows.append({"year": year, "controller": name, "seed": seed, "fallbacks": c.n_fallback,
                         **metrics(tr)})
            if s == 0:
                keep[(year, name)] = tr
df = pd.DataFrame(rows)
df.to_csv(RESULTS / f"rmpc_check{SFX}.csv", index=False, float_format="%.3f")
print(df.groupby(["year", "controller"])[["water_mm", "viol_pct", "viol_steps", "worst_deficit_mm",
                                           "fallbacks"]].mean().round(2).to_string())

fig, axes = plt.subplots(1, 2, figsize=(12, 4), gridspec_kw={"width_ratios": [1, 2]})
lead = 6 * np.arange(1, 9)
axes[0].bar(lead - 1.6, m_rain, width=1.5, color="#08519c", label="rain-aware: rain in forecast")
axes[0].bar(lead, m_dry, width=1.5, color="#6baed6", label="rain-aware: no rain")
axes[0].bar(lead + 1.6, m, width=1.5, color="#d9d9d9", label="fixed (comparison)")
axes[0].legend(frameon=False, fontsize=8, loc="upper left")
axes[0].set_xticks(6 * np.arange(1, 9))
axes[0].set_xlabel("Steps ahead in the plan [h]")
axes[0].set_ylabel("Margin m_k [mm]")
axes[0].set_title(f"Margins from {CALIB_YEAR} forecasts (level 1)")
if SEASON == "wet":            # a week with moderate rain (closest to 15 mm) in the 2024 test season
    w24 = season(2024, SEASON, W)
    weekly_rain = w24["rain"].rolling(28).sum()
    end = (weekly_rain - 15).abs().idxmin()
    sl = slice(end - pd.Timedelta(days=7), end)
    WEEK_TXT = f"One week with rain, {end:%b %Y}"
else:
    sl = slice("2024-07-08", "2024-07-14")
    WEEK_TXT = "One week, July 2024"
ymax = 30.0
for name, col, lab in [("cempc", "#e6550d", "CEMPC"), ("rmpc", "#3182bd", "Robust MPC (rain-aware)"),
                       ("rmpc_fixed", "#9ecae1", "Robust MPC, fixed margin")]:
    tr = keep[(2024, name)].loc[sl]
    axes[1].step(tr.index, tr["x_next"], where="post", color=col, lw=1.6, label=lab)
    ymax = max(ymax, tr["x_next"].max())
axes[1].axhline(X_MIN, color="k", ls="--", lw=0.8)
axes[1].set_ylim(29, np.ceil(ymax + 0.5))
axes[1].set_ylabel("Soil water x [mm]")
axes[1].set_title(f"{WEEK_TXT}, typical forecast (level 1)")
axes[1].legend(frameon=False, loc="upper right", fontsize=8)
for a in axes:
    for s_ in ["top", "right"]:
        a.spines[s_].set_visible(False)
fig.tight_layout()
fig.savefig(FIG / f"rmpc_margin{SFX}.png", dpi=150)
