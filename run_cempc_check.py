"""
Phase B step 6 check: CEMPC with a perfect forecast (level 0) and a typical forecast (level 1),
May-Oct 2023-2025, 5 seeds, next to the tuned simple rule.
Output: results/cempc_check.csv, figures/cempc_week.png
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from config import RESULTS, FIG, X_MIN, RULE_TUNED
from data import load_weather_6h, season
from simulator import simulate, metrics, initial_state
from forecast import NoisyForecast, PerfectForecast
from controllers.mpc import CEMPC
from controllers.baselines import RuleBased

W = load_weather_6h()
SEEDS = range(5)
rows, keep = [], {}
for year in (2023, 2024, 2025):
    w = season(year, "dry", W)
    x0 = initial_state(year, "dry", W)
    tr = simulate(RuleBased(**RULE_TUNED), w, PerfectForecast(w), x0=x0)
    rows.append({"year": year, "controller": "rule (tuned)", "level": np.nan, "seed": np.nan, **metrics(tr)})
    keep[(year, "rule")] = tr
    for level in (0.0, 1.0):
        for seed in (SEEDS if level > 0 else [0]):
            c = CEMPC()
            tr = simulate(c, w, NoisyForecast(w, level, seed), x0=x0)
            rows.append({"year": year, "controller": "cempc", "level": level, "seed": seed,
                         "fallbacks": c.n_fallback, **metrics(tr)})
            if seed == 0:
                keep[(year, f"cempc L{level:g}")] = tr
df = pd.DataFrame(rows)
df.to_csv(RESULTS / "cempc_check.csv", index=False, float_format="%.3f")
summary = (df.groupby(["year", "controller", "level"], dropna=False)
           [["water_mm", "viol_pct", "worst_deficit_mm"]].agg(["mean", "min", "max"]).round(2))
pd.set_option("display.width", 200)
print(summary.to_string())
print("fallbacks used:", int(df["fallbacks"].fillna(0).sum()))

# ---- one week in July 2024: CEMPC hugs 30 mm; with forecast errors it dips below
sl = slice("2024-07-08", "2024-07-14")
fig, ax = plt.subplots(figsize=(11, 4))
for key, col, lab in [((2024, "rule"), "#9e9e9e", "simple rule (tuned)"),
                      ((2024, "cempc L0"), "#3182bd", "CEMPC, perfect forecast"),
                      ((2024, "cempc L1"), "#e6550d", "CEMPC, typical forecast (level 1)")]:
    tr = keep[key].loc[sl]
    ax.step(tr.index, tr["x_next"], where="post", color=col, lw=1.6, label=lab)
ax.axhline(X_MIN, color="k", ls="--", lw=0.8)
ax.set_ylabel("Soil water x [mm]")
ax.set_title("One week, July 2024: CEMPC keeps the soil exactly at 30 mm")
ax.legend(frameon=False, ncol=3, loc="upper center")
ax.set_ylim(28, 36)
for s in ["top", "right"]:
    ax.spines[s].set_visible(False)
fig.tight_layout()
fig.savefig(FIG / "cempc_week.png", dpi=150)
