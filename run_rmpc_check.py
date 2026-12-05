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
from config import RESULTS, FIG, X_MIN, CALIB_YEAR, TEST_YEARS
from data import load_weather_6h, season
from simulator import simulate, metrics, initial_state
from forecast import NoisyForecast
from margin import compute_margin, TEST_SEED_OFFSET
from controllers.mpc import CEMPC, RobustMPC

LEVEL = 1.0
W = load_weather_6h()
m = compute_margin(season(CALIB_YEAR, "dry", W), LEVEL)
pd.DataFrame({"k": np.arange(1, 9), "lead_h": 6 * np.arange(1, 9), "m_k_mm": m}).to_csv(
    RESULTS / "margin_level1.csv", index=False, float_format="%.3f")
print("m_k [mm]:", np.round(m, 2))

rows, keep = [], {}
for year in TEST_YEARS:
    w = season(year, "dry", W)
    x0 = initial_state(year, "dry", W)
    for s in range(5):
        seed = TEST_SEED_OFFSET + s
        for name, make in [("cempc", CEMPC), ("rmpc", lambda: RobustMPC(m))]:
            c = make()
            tr = simulate(c, w, NoisyForecast(w, LEVEL, seed), x0=x0)
            rows.append({"year": year, "controller": name, "seed": seed, "fallbacks": c.n_fallback,
                         **metrics(tr)})
            if s == 0:
                keep[(year, name)] = tr
df = pd.DataFrame(rows)
df.to_csv(RESULTS / "rmpc_check.csv", index=False, float_format="%.3f")
print(df.groupby(["year", "controller"])[["water_mm", "viol_pct", "viol_steps", "worst_deficit_mm",
                                           "fallbacks"]].mean().round(2).to_string())

fig, axes = plt.subplots(1, 2, figsize=(12, 4), gridspec_kw={"width_ratios": [1, 2]})
axes[0].bar(6 * np.arange(1, 9), m, width=4, color="#3182bd")
axes[0].set_xticks(6 * np.arange(1, 9))
axes[0].set_xlabel("Steps ahead in the plan [h]")
axes[0].set_ylabel("Margin m_k [mm]")
axes[0].set_title(f"Safety margin from {CALIB_YEAR} forecasts (level 1)")
sl = slice("2024-07-08", "2024-07-14")
for name, col, lab in [("cempc", "#e6550d", "CEMPC"), ("rmpc", "#3182bd", "Robust MPC (x ≥ 30 + m_k)")]:
    tr = keep[(2024, name)].loc[sl]
    axes[1].step(tr.index, tr["x_next"], where="post", color=col, lw=1.6, label=lab)
axes[1].axhline(X_MIN, color="k", ls="--", lw=0.8)
axes[1].set_ylim(29, 33)
axes[1].set_ylabel("Soil water x [mm]")
axes[1].set_title("One week, July 2024, typical forecast (level 1)")
axes[1].legend(frameon=False, loc="upper right")
for a in axes:
    for s_ in ["top", "right"]:
        a.spines[s_].set_visible(False)
fig.tight_layout()
fig.savefig(FIG / "rmpc_margin.png", dpi=150)
