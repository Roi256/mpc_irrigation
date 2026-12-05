"""
All fixed parameters of the project in one place.
Every value here is also recorded in the Decision Log (D-xx numbers in comments).
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
FIG = ROOT / "figures"
RESULTS = ROOT / "results"

# ---- soil-water model (paper, Sec. VI-A)                               D-01
DT_HOURS = 6            # sampling time [h]
C_LOSS = 0.025          # drainage/percolation fraction per step
A = 1.0 - C_LOSS        # x_{k+1} = A x_k + u_k + d_k
X_MIN = 30.0            # lower soil-water limit [mm]                    D-02
U_MAX = 10.0            # max irrigation per step [mm]                   D-02
HORIZON = 8             # MPC prediction horizon, 8 x 6 h = 48 h          D-03

# ---- simulation setup (Phase A)
X0 = 40.0               # fallback initial soil water [mm] (only when no warm-up data)   D-12
# D-12: x0 is computed, not chosen: simulate the 30 days before the season start with the
# simple rule (paper parameters), starting from X_MIN, and take the soil water at the start.
WARMUP_DAYS = 30
WARMUP_X_START = 30.0   # after 30 days only A^120 ~ 5% of it remains
CALIB_YEAR = 2023       # calibration / tuning year                          D-10
TEST_YEARS = (2024, 2025)
SEASONS = {             # (start month-day, end month-day inclusive)          D-11
    "year": ("01-01", "12-31"),    # whole year: MAIN season
    "wet": ("11-01", "04-30"),     # Israeli rainy season, 1 Nov (year-1) - 30 Apr (year): paper comparison
    "dry": ("05-01", "10-31"),     # the paper's months (May-Oct): short extra comparison
}
# A season is labelled by the year in which it ENDS (wet 2023 = Nov 2022 - Apr 2023).
DEFAULT_SEASON = "year"

# ---- day/night (Addition 2): local hour where each 6-h block starts      D-14
DAY_BLOCKS = (6, 12)     # 06-12, 12-18
NIGHT_BLOCKS = (18, 0)   # 18-24, 00-06

STEPS_PER_DAY = 24 // DT_HOURS

# ---- tuned baselines (Phase B step 4, run_tune_baselines.py, May-Oct 2023)     D-22
# per season, copied from results/baselines_tuned_<season>.json (run_tune_baselines.py <season>)
TUNED = {
    "year": {"rule": {"delta": 32.75, "C": 2.75}, "weekly": {"a": 0.025, "b": 3.3}},
    "wet": {"rule": {"delta": 32.25, "C": 2.25}, "weekly": {"a": 0.02, "b": 2.8}},
    "dry": {"rule": {"delta": 32.75, "C": 2.75}, "weekly": {"a": 0.045, "b": 3.9}},
}
RULE_TUNED = TUNED["dry"]["rule"]        # kept for older scripts (May-Oct)
WEEKLY_TUNED = TUNED["dry"]["weekly"]
