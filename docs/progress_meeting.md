# Progress Meeting – MPC in Irrigation Systems

> Snapshot of the live doc (https://claude.ai/artifact/WwJaCp7pNmHCQEGzXT5Qfn), 5 Dec 2026. Meeting: 23 Dec 2026.

Roi Yanai, Maya Ran Bashusha. Step 1 (reproduction of Shang et al. on Israeli weather) is complete: our four controllers rank the same way as in the paper.

## Setup

We use the paper's model and constraints unchanged and run them on Bet Dagan weather, May–Oct, tuning on 2023 and testing on 2024–2025.

- **Model (paper):** x(k+1) = (1−c)·x(k) + u(k) + v(k) + w(k), Δt = 6 h, c = 0.025, x ≥ 30 mm, 0 ≤ u ≤ 10 mm, horizon 8 steps (48 h), cost Σu².
- **Weather:** IMS Bet Dagan, 10-min data 2023–2025, summed to 6-h steps; evaporation by Hargreaves as in the paper (summer mean 5.7 mm/day).
- **Forecasts:** synthetic = real weather + error growing with lead time; level 1 matches real 1–2 day evaporation forecasts (≈ 12% error).
- **Controllers:**
    - **Weekly schedule:** u = max(b − a·x, 0) fixed for a week; tuned a = 0.045, b = 3.9 mm.
    - **Simple rule:** water C when x ≤ δ; tuned δ = 32.75 mm, C = 2.75 mm.
    - **CEMPC:** the paper's MPC, trusts the forecast.
    - **Robust MPC:** x ≥ 30 + m_k, with m_k = 95th percentile of the 2023 drier-than-planned forecast error (0.2 mm one step ahead to 2.7 mm at 48 h).
- **Tuning:** the paper's criterion (least water with zero violations on 2023), plus the condition that neighbouring settings are also safe, so the choice is not a lucky edge point.
- **Initial soil water:** from an April warm-up with the simple rule (31.7–33.8 mm).

## Results (test years 2024–2025)

The robust MPC is safe and uses 1.0% less water than the simple rule; CEMPC uses 2.5% less but ends 35% of steps below 30 mm. Values are means of 2024 and 2025, typical forecast (level 1), MPCs also over 5 forecast seeds.

| Controller | Water [mm] | vs. simple rule | Steps below 30 mm | Paper: water [mm] (vs. rule) | Paper: below 30 mm |
| --- | --- | --- | --- | --- | --- |
| Weekly schedule | 1,626 | +7.8% | 0% | 1,403 (+59%) | 0% |
| Simple rule | 1,508 | — | 0% | 882 | 0% |
| Robust MPC | 1,493 | −1.0% | 0.04% | 856 (−2.9%) | 0% |
| CEMPC | 1,470 | −2.5% | 35% | 840 (−4.7%) | 15% |
| Best possible (perfect knowledge) | 1,468 | −2.7% | 0% | — | — |

Water use (left) and safety (right) per controller:

![Water use and safety per controller, May–Oct mean of 2024–2025](../figures/phase_c_overview.png)

## Findings

1. **Same ranking as the paper.** CEMPC uses the least water but is unsafe; the robust MPC is safe and beats the simple rule; the weekly schedule uses the most.
2. **Smaller savings in Israel.** The robust MPC saves 1% vs. the simple rule (paper 3%), and the weekly schedule is only 8% worse (paper 59%). May–Oct in Bet Dagan has 14–33 mm of rain, so there is little rain for a forecast to plan around.
3. **The robust MPC is near the limit.** It uses only 25 mm (1.7%) more than a controller that knows the whole season in advance.
4. **The margin is conservative in closed loop.** Designed for 95% per step, it gives 0.04% violations, because the MPC re-plans every 6 h and corrects errors before they accumulate.
5. **CEMPC fails more often than in the paper** (35% vs. 15%). It holds x exactly at 30 mm, so any drier-than-forecast step ends below the limit.

## Questions for the professor

1. What is the deadline and the expected format of the final report?
2. Is the extra tuning condition (neighbouring settings must also be safe) acceptable, or should we use exactly the paper's criterion and report the test-year violations?
3. Addition 1 will also run on the whole year, where rain forecasts matter. The paper's model has no upper limit on soil water (winter peaks reach 100–138 mm). May we add a simple field-capacity cap for those runs?
4. Is a synthetic forecast with an extra evaporation-error term (to match real forecast accuracy) acceptable in place of archived forecasts?

## Next steps

- **Addition 1, forecast quality (late Dec – early Jan):** sweep the forecast error level from perfect to poor, several seeds per level, with m_k recomputed at each level; on May–Oct and on the whole year. Output: water and violations vs. forecast error, and the error level where MPC stops beating the simple rule.
- **Addition 2, day/night cost (January):** cost Σ R_k·u_k² with R_day > R_night, lifted model with one step = one day (4 × 6 h). Check: with R_day = R_night it matches the normal MPC. Then sweep R_day/R_night and measure the night share of water and the extra water used.
- **Report:** sections on the paper, model and methods are being drafted now; results sections follow each addition.
