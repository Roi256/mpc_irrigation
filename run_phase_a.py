"""
Phase A check run: simulator + metrics with the two classic controllers (PAPER parameters,
not tuned yet) and no irrigation, on every year and both season options.
Output: results/phase_a_metrics.csv, figures/phase_a_soil_2023.png
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from config import RESULTS, FIG, X_MIN, SEASONS
from data import load_weather_6h, season
from simulator import simulate, metrics, initial_state
from forecast import PerfectForecast
from controllers.baselines import NoIrrigation, RuleBased, WeeklySchedule

RESULTS.mkdir(exist_ok=True)
FIG.mkdir(exist_ok=True)
W = load_weather_6h()
rows, trajs = [], {}
for sname in SEASONS:
    for year in (2023, 2024, 2025):
        w = season(year, sname, W)
        x0 = initial_state(year, sname, W)
        for ctrl in (NoIrrigation(), RuleBased(), WeeklySchedule()):
            tr = simulate(ctrl, w, PerfectForecast(w), x0=x0)
            trajs[(sname, year, ctrl.name)] = tr
            rows.append({"season": sname, "year": year, "controller": ctrl.name, "x0_mm": x0,
                         "rain_mm": w["rain"].sum(), "ET_mm": w["ET"].sum(), **metrics(tr)})
df = pd.DataFrame(rows)
df.to_csv(RESULTS / "phase_a_metrics.csv", index=False, float_format="%.2f")
pd.set_option("display.width", 200)
print(df.round(1).to_string(index=False))

fig, axes = plt.subplots(2, 1, figsize=(11, 6), sharex=True)
for name, col in [("rule", "#2b6cb0"), ("weekly", "#dd6b20"), ("none", "#888888")]:
    tr = trajs[("dry", 2023, name)]
    axes[0].plot(tr.index, tr["x_next"], color=col, lw=0.8, label=name)
    if name != "none":
        axes[1].plot(tr.index, tr["u"].rolling(4).sum(), color=col, lw=0.8, label=name)
axes[0].axhline(X_MIN, color="k", ls="--", lw=0.8)
axes[0].set_ylabel("Soil water x [mm]")
axes[0].set_ylim(0, 80)
axes[0].set_title("Phase A check: May–Oct 2023, paper parameters (not tuned yet)")
axes[0].legend(frameon=False, ncol=3)
axes[1].set_ylabel("Irrigation [mm/day]")
for a in axes:
    for s in ["top", "right"]:
        a.spines[s].set_visible(False)
fig.tight_layout()
fig.savefig(FIG / "phase_a_soil_2023.png", dpi=150)
