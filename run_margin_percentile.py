"""
Finding (report Sec. 5): the 95 % per-step margin is conservative in closed loop.
Rain-aware robust MPC with margins at the 95th, 90th and 80th percentile, test years 2024-2025.
Usage: python run_margin_percentile.py [year|wet|dry]   ->  results/margin_percentile_<season>.csv
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))
import numpy as np
import pandas as pd
from config import RESULTS, DEFAULT_SEASON, CALIB_YEAR, TEST_YEARS, TUNED
from data import load_weather_6h, season
from simulator import simulate, metrics, initial_state
from forecast import NoisyForecast, PerfectForecast
from margin import compute_margin_rain_aware, TEST_SEED_OFFSET
from controllers.mpc import RainAwareRobustMPC
from controllers.baselines import RuleBased

SEASON = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_SEASON
W = load_weather_6h()
cal = season(CALIB_YEAR, SEASON, W)
rule_w = np.mean([metrics(simulate(RuleBased(**TUNED[SEASON]["rule"]), season(y, SEASON, W),
                                   PerfectForecast(season(y, SEASON, W)), x0=initial_state(y, SEASON, W)))["water_mm"]
                  for y in TEST_YEARS])
rows = []
for q in (95, 90, 80):
    m_rain, m_dry = compute_margin_rain_aware(cal, 1.0, q=q)
    res = []
    for y in TEST_YEARS:
        w = season(y, SEASON, W)
        x0 = initial_state(y, SEASON, W)
        for s in range(5):
            res.append(metrics(simulate(RainAwareRobustMPC(m_rain, m_dry), w,
                                        NoisyForecast(w, 1.0, TEST_SEED_OFFSET + s), x0=x0)))
    water = np.mean([r["water_mm"] for r in res])
    rows.append({"percentile": q, "m_rain_48h_mm": m_rain[-1], "m_dry_48h_mm": m_dry[-1],
                 "water_mm": water, "vs_rule_pct": 100 * (water / rule_w - 1),
                 "viol_pct": np.mean([r["viol_pct"] for r in res])})
df = pd.DataFrame(rows)
df.to_csv(RESULTS / f"margin_percentile_{SEASON}.csv", index=False, float_format="%.3f")
print(SEASON, f"(rule {rule_w:.1f} mm)")
print(df.round(2).to_string(index=False))
