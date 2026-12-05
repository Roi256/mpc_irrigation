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
# D-12: x0 for each dry season is computed, not chosen: simulate 1 Apr - 30 Apr with the
# simple rule (paper parameters), starting from X_MIN, and take the soil water on 1 May.
WARMUP_START = "04-01"
WARMUP_X_START = 30.0   # start of the warm-up month; after 30 days only A^120 ~ 5% of it remains
CALIB_YEAR = 2023       # calibration / tuning year                          D-10
TEST_YEARS = (2024, 2025)
SEASONS = {             # (start month-day, end month-day inclusive)          D-11
    "dry": ("05-01", "10-31"),     # paper's season (May-Oct)
    "year": ("01-02", "12-31"),    # whole year (2023 data start on 2 Jan)
}
DEFAULT_SEASON = "dry"

# ---- day/night (Addition 2): local hour where each 6-h block starts      D-14
DAY_BLOCKS = (6, 12)     # 06-12, 12-18
NIGHT_BLOCKS = (18, 0)   # 18-24, 00-06

STEPS_PER_DAY = 24 // DT_HOURS

# ---- tuned baselines (Phase B step 4, run_tune_baselines.py, May-Oct 2023)     D-22
RULE_TUNED = {"delta": 32.75, "C": 2.75}      # simple rule: water C if x <= delta
WEEKLY_TUNED = {"a": 0.045, "b": 3.9}         # weekly: u = max(b - a*x_week_start, 0)
