"""
Phase B, step 4: tune the weekly schedule (a, b) and the simple rule (delta, C) on May-Oct 2023,
then test the chosen values on 2024 and 2025.
Output: results/tuning_rule.npz, results/tuning_weekly.npz, results/baselines_tuned.csv,
        figures/tuning_baselines.png
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))
import json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from config import DEFAULT_SEASON, RESULTS, FIG, CALIB_YEAR, TEST_YEARS
from data import load_weather_6h, season
from simulator import simulate, metrics, initial_state
from forecast import PerfectForecast
from tuning import grid, best_safe, RULE_GRID, WEEKLY_GRID, make_rule, make_weekly

SEASON = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_SEASON   # "year" (main) or "dry" (May-Oct)
SFX = f"_{SEASON}"
SEASON_TXT = {"year": "whole year", "wet": "rainy season (Nov–Apr)", "dry": "May–Oct"}[SEASON]
RESULTS.mkdir(exist_ok=True)
W = load_weather_6h()
w_cal = season(CALIB_YEAR, SEASON, W)
x0_cal = initial_state(CALIB_YEAR, SEASON, W)

rw, rv = grid(make_rule, RULE_GRID["delta"], RULE_GRID["C"], w_cal, x0_cal)
delta, C, rule_water = best_safe(rw, rv, RULE_GRID["delta"], RULE_GRID["C"])
delta_e, C_e, _ = best_safe(rw, rv, RULE_GRID["delta"], RULE_GRID["C"], robust=False)
ww, wv = grid(make_weekly, WEEKLY_GRID["a"], WEEKLY_GRID["b"], w_cal, x0_cal)
a, b, weekly_water = best_safe(ww, wv, WEEKLY_GRID["a"], WEEKLY_GRID["b"])
a_e, b_e, _ = best_safe(ww, wv, WEEKLY_GRID["a"], WEEKLY_GRID["b"], robust=False)
np.savez(RESULTS / f"tuning_rule{SFX}.npz", water=rw, viol=rv, **RULE_GRID)
np.savez(RESULTS / f"tuning_weekly{SFX}.npz", water=ww, viol=wv, **WEEKLY_GRID)
tuned = {"rule": {"delta": delta, "C": C}, "weekly": {"a": a, "b": b},
         "edge_pick (paper criterion only)": {"rule": {"delta": delta_e, "C": C_e},
                                              "weekly": {"a": a_e, "b": b_e}}}
(RESULTS / f"baselines_tuned{SFX}.json").write_text(json.dumps(tuned, indent=2))
print("Tuned on", CALIB_YEAR, SEASON, json.dumps(tuned))

# ---- apply to every year (2023 = in-sample, 2024/2025 = test)
rows = []
for year in (CALIB_YEAR, *TEST_YEARS):
    w = season(year, SEASON, W)
    x0 = initial_state(year, SEASON, W)
    for name, ctrl in [("rule", make_rule(delta, C)), ("weekly", make_weekly(a, b)),
                       ("rule (edge)", make_rule(delta_e, C_e)), ("weekly (edge)", make_weekly(a_e, b_e)),
                       ("rule (paper)", make_rule(33.0, 3.0)), ("weekly (paper)", make_weekly(0.07, 6.4))]:
        m = metrics(simulate(ctrl, w, PerfectForecast(w), x0=x0))
        rows.append({"year": year, "use": "calib" if year == CALIB_YEAR else "test",
                     "controller": name, **m})
df = pd.DataFrame(rows)
df.to_csv(RESULTS / f"baselines_tuned{SFX}.csv", index=False, float_format="%.2f")
print(df[["year", "use", "controller", "water_mm", "viol_pct", "viol_steps", "worst_deficit_mm",
          "irrig_events"]].round(2).to_string(index=False))

# ---- figure: water use over each grid, unsafe pairs grey (like paper Fig. 4)
fig, axes = plt.subplots(1, 2, figsize=(12, 4.6))
panels = [(axes[0], rw, rv, RULE_GRID["C"], RULE_GRID["delta"], "Irrigation per step C [mm]",
           "Threshold δ [mm]", (C, delta), (C_e, delta_e), "Simple rule"),
          (axes[1], ww, wv, WEEKLY_GRID["b"], WEEKLY_GRID["a"], "Offset b [mm]",
           "Slope a [–]", (b, a), (b_e, a_e), "Weekly schedule")]
for ax, water, viol, xv, yv, xl, yl, best, edge, title in panels:
    safe = np.ma.masked_where(viol > 0, water)
    unsafe = np.ma.masked_where(viol == 0, np.ones_like(water))
    dx, dy = xv[1] - xv[0], yv[1] - yv[0]
    ext = [xv[0] - dx / 2, xv[-1] + dx / 2, yv[0] - dy / 2, yv[-1] + dy / 2]   # cell centres on values
    ax.imshow(unsafe, origin="lower", aspect="auto", extent=ext, cmap=ListedColormap(["#d9d9d9"]))
    im = ax.imshow(safe, origin="lower", aspect="auto", extent=ext, cmap="Blues",
                   vmin=np.min(water[viol == 0]), vmax=np.percentile(water[viol == 0], 95))
    ax.plot(*edge, marker="x", ms=8, color="#555555", mew=2, label=f"edge pick ({edge[1]:g}, {edge[0]:g})")
    ax.plot(*best, marker="o", ms=9, mfc="none", mec="#c0392b", mew=2,
            label=f"chosen ({best[1]:g}, {best[0]:g})")
    ax.legend(loc="upper left", fontsize=8, frameon=True)
    ax.set_xlabel(xl)
    ax.set_ylabel(yl)
    ax.set_title(f"{title}: total water, {SEASON_TXT} {CALIB_YEAR}")
    cb = fig.colorbar(im, ax=ax)
    cb.set_label("Total water [mm] (grey = falls below 30 mm)")
fig.tight_layout()
fig.savefig(FIG / f"tuning_baselines{SFX}.png", dpi=150)
