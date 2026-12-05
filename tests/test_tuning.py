import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import numpy as np
from tuning import best_safe


def test_robust_pick_skips_isolated_safe_cell():
    water = np.array([[1., 9, 9, 9], [9, 5, 6, 7], [9, 6, 6, 7], [9, 7, 7, 7], [9, 8, 8, 8]])
    viol = np.ones_like(water)
    viol[0, 0] = 0                      # isolated cheap safe cell
    viol[1:, 1:] = 0                    # safe block
    p = np.arange(5.0), np.arange(4.0)
    assert best_safe(water, viol, *p, robust=False)[:2] == (0.0, 0.0)
    assert best_safe(water, viol, *p, robust=True)[:2] == (2.0, 2.0)   # first cell with all 8 neighbours safe
