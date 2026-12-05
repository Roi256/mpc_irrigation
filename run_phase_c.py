"""
Phase C: the reproduction (Step 1). All four controllers on May-Oct 2023 (calibration) and
2024-2025 (test), typical forecast (level 1), 5 test seeds for the MPCs.
References: CEMPC with a perfect forecast, and the best possible schedule (LP, perfect knowledge).

Output: results/phase_c_runs.csv, results/phase_c_summary.csv, results/phase_c_monthly.csv
        figures/phase_c_overview.png, figures/phase_c_soil_2024.png, figures/phase_c_monthly.png
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))
import numpy as np
import pandas as pd
import cvxpy as cp
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from config import (DEFAULT_SEASON, TUNED, RESULTS, FIG, A, X_MIN, U_MAX, CALIB_YEAR, TEST_YEARS)
from data import load_weather_6h, season
from simulator import simulate, metrics, initial_state
from forecast import NoisyForecast, PerfectForecast
from margin import compute_margin, compute_margin_rain_aware, TEST_SEED_OFFSET
from controllers.baselines import RuleBased, WeeklySchedule
from controllers.mpc import CEMPC, RobustMPC, RainAwareRobustMPC

LEVEL = 1.0
N_SEEDS = 5
YEARS = (CALIB_YEAR, *TEST_YEARS)
ORDER = ["weekly", "rule", "rmpc", "cempc"]       # the four controllers (rmpc = rain-aware, D-32)
LABEL = {"weekly": "Weekly schedule", "rule": "Simple rule", "rmpc": "Robust MPC", "rmpc_fixed": "Robust MPC, fixed margin", "cempc": "CEMPC",
         "cempc_perfect": "CEMPC, perfect forecast", "best": "Best possible (perfect knowledge)"}
COLOR = {"weekly": "#9e9e9e", "rule": "#636363", "rmpc": "#3182bd", "rmpc_fixed": "#9ecae1", "cempc": "#e6550d"}
PAPER = {"weekly": (1403.00, 0.0), "rule": (882.00, 0.0), "cempc": (840.42, 15.0), "rmpc": (856.28, 0.0)}

SEASON = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_SEASON   # "year" (main) or "dry" (May-Oct)
SFX = f"_{SEASON}"
SEASON_TXT = {"year": "whole year", "wet": "rainy season (Nov–Apr)", "dry": "May–Oct"}[SEASON]
W = load_weather_6h()
margin = compute_margin(season(CALIB_YEAR, SEASON, W), LEVEL)
m_rain, m_dry = compute_margin_rain_aware(season(CALIB_YEAR, SEASON, W), LEVEL)
print("margin (fixed):", np.round(margin, 2))
print("margin rain / dry:", np.round(m_rain, 2), np.round(m_dry, 2))


def best_possible(w, x0):
    d = w["net"].to_numpy()
    n = len(d)
    u, x = cp.Variable(n), cp.Variable(n + 1)
    cp.Problem(cp.Minimize(cp.sum(u)), [x[0] == x0, x[1:] == A * x[:-1] + u + d,
                                        x[1:] >= X_MIN, u >= 0, u <= U_MAX]).solve(solver="HIGHS")
    return float(u.value.sum())


runs, trajs = [], {}
for year in YEARS:
    w = season(year, SEASON, W)
    x0 = initial_state(year, SEASON, W)
    use = "calib" if year == CALIB_YEAR else "test"
    base = {"year": year, "use": use, "rain_mm": w["rain"].sum(), "ET_mm": w["ET"].sum()}
    for name, ctrl in [("weekly", WeeklySchedule(**TUNED[SEASON]["weekly"])), ("rule", RuleBased(**TUNED[SEASON]["rule"]))]:
        tr = simulate(ctrl, w, PerfectForecast(w), x0=x0)
        trajs[(year, name)] = tr
        runs.append({**base, "controller": name, "seed": np.nan, **metrics(tr)})
    for s in range(N_SEEDS):
        seed = TEST_SEED_OFFSET + s
        fc = NoisyForecast(w, LEVEL, seed)
        for name, ctrl in [("cempc", CEMPC()), ("rmpc", RainAwareRobustMPC(m_rain, m_dry)),
                           ("rmpc_fixed", RobustMPC(margin))]:
            tr = simulate(ctrl, w, fc, x0=x0)
            if s == 0:
                trajs[(year, name)] = tr
            runs.append({**base, "controller": name, "seed": seed, **metrics(tr)})
    tr = simulate(CEMPC(), w, NoisyForecast(w, 0.0), x0=x0)
    runs.append({**base, "controller": "cempc_perfect", "seed": np.nan, **metrics(tr)})
    runs.append({**base, "controller": "best", "seed": np.nan, "water_mm": best_possible(w, x0),
                 "viol_pct": 0.0})
runs = pd.DataFrame(runs)
runs.to_csv(RESULTS / f"phase_c_runs{SFX}.csv", index=False, float_format="%.3f")

# ---- summary: mean over seeds, then per year and the test-year average
cols = ["water_mm", "viol_pct", "viol_steps", "worst_deficit_mm", "drain_loss_mm", "irrig_events"]
per_year = runs.groupby(["controller", "year", "use"], sort=False)[cols].mean().reset_index()
test = per_year[per_year["use"] == "test"].groupby("controller", sort=False)[cols].mean()
test["worst_deficit_mm"] = runs[runs["use"] == "test"].groupby("controller")["worst_deficit_mm"].max()
rule_w = test.loc["rule", "water_mm"]
test["vs_rule_pct"] = 100 * (test["water_mm"] / rule_w - 1)
test["paper_water_mm"] = [PAPER.get(c, (np.nan,))[0] for c in test.index]
test["paper_viol_pct"] = [PAPER.get(c, (np.nan, np.nan))[1] for c in test.index]
test["paper_vs_rule_pct"] = 100 * (test["paper_water_mm"] / PAPER["rule"][0] - 1)
test = test.loc[["weekly", "rule", "rmpc", "cempc", "rmpc_fixed", "cempc_perfect", "best"]]
test.to_csv(RESULTS / f"phase_c_summary{SFX}.csv", float_format="%.2f")
pd.set_option("display.width", 220)
print("Test years 2024-2025 (mean; MPCs also over 5 seeds):")
print(test.round(2).to_string())
print("\nPer year:")
print(per_year.pivot(index="controller", columns="year", values="water_mm").round(1).to_string())

# ---- ranking check (paper: CEMPC least water but violations; robust MPC safe, < rule; weekly most)
t = test
water_ok = (t.loc["cempc", "water_mm"] < t.loc["rmpc", "water_mm"] < t.loc["rule", "water_mm"]
            < t.loc["weekly", "water_mm"])
safety_ok = (t.loc["cempc", "viol_pct"] > 5 and t.loc["rmpc", "viol_pct"] < 1
             and t.loc["rule", "viol_pct"] == 0 and t.loc["weekly", "viol_pct"] == 0)
order = " < ".join(t.loc[ORDER, "water_mm"].sort_values().index)
print(f"\nWater order: {order}  (paper: cempc < rmpc < rule < weekly) -> {'same' if water_ok else 'DIFFERENT'}")
print(f"Safety pattern (only CEMPC violates): {'same' if safety_ok else 'DIFFERENT'}")
print(f"Fixed-margin robust MPC (comparison) vs rule: {t.loc['rmpc_fixed', 'vs_rule_pct']:+.2f}% water, {t.loc['rmpc_fixed', 'viol_pct']:.2f}% violations")


# ---- monthly water (like the paper's Table I), test-year mean
mon = []
for (year, name), tr in trajs.items():
    if year in TEST_YEARS:
        m = tr["u"].groupby(tr.index.month).sum()
        mon.append(pd.DataFrame({"controller": name, "year": year, "month": m.index, "water_mm": m.values}))
mon = pd.concat(mon).groupby(["controller", "month"])["water_mm"].mean().unstack("month")
mon = mon.loc[ORDER]
import calendar
mon.columns = [calendar.month_abbr[m] for m in mon.columns]
mon["Total"] = mon.sum(axis=1)
mon.to_csv(RESULTS / f"phase_c_monthly{SFX}.csv", float_format="%.1f")
print("\nMonthly water, test-year mean (seed 100 for MPCs):")
print(mon.round(1).to_string())

# ---- figure 1: water and violations per controller (test years)
fig, axes = plt.subplots(1, 2, figsize=(12, 3.8), sharey=True)
lo = 50 * np.floor(0.96 * t.loc["best", "water_mm"] / 50)
hi = 50 * np.ceil(1.07 * t.loc[ORDER, "water_mm"].max() / 50)
y = np.arange(len(ORDER))[::-1]
for i, c in zip(y, ORDER):
    axes[0].hlines(i, lo, t.loc[c, "water_mm"], color="#e0e0e0", lw=1)
    axes[0].plot(t.loc[c, "water_mm"], i, "o", ms=10, color=COLOR[c])
    axes[0].text(t.loc[c, "water_mm"] + 0.015 * (hi - lo), i, f"{t.loc[c, 'water_mm']:.0f} mm", va="center", fontsize=9)
    axes[1].barh(i, t.loc[c, "viol_pct"], color=COLOR[c], height=0.6)
    axes[1].text(t.loc[c, "viol_pct"] + 0.6, i, f"{t.loc[c, 'viol_pct']:.2f} %", va="center", fontsize=9)
best = t.loc["best", "water_mm"]
axes[0].axvline(best, color="k", ls="--", lw=0.8)
axes[0].text(best - 0.004 * best, len(ORDER) - 1.5, f"best possible {best:.0f} mm", ha="right", va="center", fontsize=8)
axes[0].set_xlim(lo, hi)
axes[0].set_yticks(y)
axes[0].set_yticklabels([LABEL[c] for c in ORDER])
axes[0].set_xlabel("Total irrigation per season [mm]")
axes[0].set_title(f"Water use ({SEASON_TXT}, mean of 2024–2025)")
axes[1].set_xlim(0, 45)
axes[1].set_xlabel("Steps ending below 30 mm [%]")
axes[1].set_title("Safety")
for a in axes:
    for s_ in ["top", "right"]:
        a.spines[s_].set_visible(False)
fig.tight_layout()
fig.savefig(FIG / f"phase_c_overview{SFX}.png", dpi=150)

# ---- figure 2: soil water over the 2024 season, one small panel per controller (paper Fig. 5)
fig, axes = plt.subplots(len(ORDER), 1, figsize=(11, 7.5), sharex=True, sharey=True)
for a, c in zip(axes, ORDER):
    tr = trajs[(2024, c)]
    a.plot(tr.index, tr["x_next"], color=COLOR[c], lw=0.7)
    a.axhline(X_MIN, color="k", ls="--", lw=0.7)
    a.set_ylabel("x [mm]")
    a.text(0.005, 0.85, LABEL[c], transform=a.transAxes, fontsize=10, fontweight="bold")
    for s_ in ["top", "right"]:
        a.spines[s_].set_visible(False)
axes[0].set_ylim(28, max(52, 5 * np.ceil(max(trajs[(2024, c)]["x_next"].max() for c in ORDER) / 5)))
axes[0].set_title(f"Soil water, {SEASON_TXT} 2024 (test year, typical forecast)")
fig.tight_layout()
fig.savefig(FIG / f"phase_c_soil_2024{SFX}.png", dpi=150)

# ---- figure 3: monthly water per controller
fig, ax = plt.subplots(figsize=(12, 3.8))
months = list(mon.columns[:-1])
xm = np.arange(len(months))
wbar = 0.2
for j, c in enumerate(ORDER):
    ax.bar(xm + (j - (len(ORDER) - 1) / 2) * wbar, mon.loc[c, months], width=wbar - 0.02, color=COLOR[c], label=LABEL[c])
ax.set_xticks(xm)
ax.set_xticklabels(months)
ax.set_ylabel("Irrigation [mm per month]")
ax.set_title(f"Monthly irrigation, {SEASON_TXT}, mean of 2024–2025")
ax.legend(frameon=False, ncol=5, loc="upper left", fontsize=8)
ax.set_ylim(0, mon[months].values.max() * 1.18)
for s_ in ["top", "right"]:
    ax.spines[s_].set_visible(False)
fig.tight_layout()
fig.savefig(FIG / f"phase_c_monthly{SFX}.png", dpi=150)
