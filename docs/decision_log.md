# MPC Irrigation – Decision Log

> Snapshot of the live decision log (https://claude.ai/artifact/XK59vKPfnNfW9LPgTBsZ3e), 5 Dec 2026.
> The live doc is the master copy; IDs (D-xx) match the comments in the code.

## How to use this log

- **One row per decision.** Add a row before merging any code that makes a new choice.
- **ID** stays fixed for good. A changed decision keeps its ID; the old value goes to the Change history.
- **Why** is one sentence you could paste into the report.
- **Source:** paper, proposal, professor email, data check, or our choice.
- **Status:** Approved = agreed with the professor · Decided = agreed by both of us · Proposed = set as default, waiting for the other teammate · Open = not decided yet.
- **Report** = the report section where the choice belongs.

## Fixed by the proposal and the professor

| ID | Decision | Choice | Why | Source | Status | Report |
| --- | --- | --- | --- | --- | --- | --- |
| D-01 | Soil-water model | x(k+1) = (1−c)·x(k) + u(k) + v(k) + w(k), Δt = 6 h, c = 0.025 | Same model as the paper, so results are comparable. c comes from Iowa soil, which is a limitation. | Paper, Sec. II and VI-A | Approved | Model |
| D-02 | Limits | x_min = 30 mm, u_max = 10 mm. The active constraint is x ≥ 30 mm. | Paper values. | Paper, Sec. VI-A | Approved | Model |
| D-03 | Prediction horizon | H = 8 steps (48 h) | Paper value. | Paper | Approved | Controllers |
| D-04 | MPC cost and evaluation | Cost Σu² as in the paper. Controllers are compared by total water Σu, not by the cost value. | The paper uses Σu² "to minimize water usage" and gives no other reason; total water is the real goal. | Professor email 2 | Approved | Model, Discussion |
| D-05 | Controllers | Weekly schedule, simple rule, CEMPC, robust MPC | The paper's four controllers. | Paper, proposal | Approved | Controllers |
| D-06 | Robust MPC | x(k) ≥ 30 + m(k). m(k) = 95th percentile of the accumulated drier-than-planned error e(k) = Σ A^(k−1−i)·w(i), computed on 2023 and recomputed for each forecast-error level. | Simple replacement for the paper's machine-learning sets. It works like a chance constraint, 95% per step. | Professor email 2 | Approved | Controllers |
| D-07 | Addition 1 | Synthetic forecasts with controlled error, from perfect to poor. All four controllers run at each level, several random seeds per level. | The paper tested one forecast quality only. | Proposal | Approved | Add. 1 |
| D-08 | Addition 2 | Cost Σ R(k)·u(k)² with R_day > R_night. Keep Δt = 6 h. One lifted step = one day = 4 steps (day, day, night, night), with x ≥ 30 at all 4 inner states. | The cost changes within a day; lifting makes the problem time-invariant again. Two-step lifting was wrong for 6-h steps. | Professor email 2 | Approved | Add. 2 |
| D-09 | Check for Addition 2 | With R_day = R_night the lifted MPC must give the same result as the normal MPC. | Shows the lifting is correct. | Our choice | Decided | Add. 2 |

## Phase A: data, setup and simulator

Phase A runs May–Oct of each year, starting from a soil water computed by an April warm-up (31.7–33.8 mm), tunes on 2023 and tests on 2024–2025.

| ID | Decision | Choice | Why | Source | Status | Report |
| --- | --- | --- | --- | --- | --- | --- |
| D-10 | Calibration / test split | Tune baselines and compute m(k) on 2023. Test on 2024 and 2025. | Same idea as the paper (2016 to learn, 2017 to test). Test data never used for tuning. | Professor email 2 | Decided | Evaluation |
| D-11 | Season | 1 May – 31 Oct each year (736 steps), the paper's season. A whole-year run is also supported in the code. | Israel's irrigation season. Check: even with perfect knowledge, the most any controller can save vs. the simple rule is about 3% (May–Oct) or about 4% (whole year), so the choice barely changes the ranking. May–Oct has only 14–33 mm of rain, so rain forecast errors matter little there. The same time slots as the paper. | Our choice, data check | Decided | Data |
| D-12 | Initial soil water | x0 is computed for each season: simulate April (1–30 Apr, 120 steps) with the simple rule (δ = 33, C = 3), starting from 30 mm, and take the soil water on 1 May. Result: 32.4 mm (2023), 31.7 mm (2024), 33.8 mm (2025). Whole-year runs use 40 mm (no data before 2 Jan 2023). | Uses the real April weather instead of a number picked by hand. The warm-up start value hardly matters: starting at 60 mm instead of 30 changes x0 by at most 2.3 mm. x0 itself matters little: 30 vs. 60 mm changes the season's water by 24 mm (1.6%). | Our choice, data check | Proposed | Evaluation |
| D-13 | Metrics | Total water Σu; % of steps ending below 30 mm; worst deficit; drainage loss Σc·x; night share of water; number of irrigation steps | Total water and violations are the paper's two measures; the others explain the results and serve Addition 2. | Proposal, professor email 2 | Decided | Evaluation |
| D-14 | Day and night | Day = 06–18 local (blocks 06–12, 12–18). Night = 18–06 (blocks 18–24, 00–06). | Matches the 6-h grid and the 4-step lifting. | Our choice | Decided | Add. 2 |
| D-15 | Weather data | IMS Bet Dagan station, 10-min records, 2 Jan 2023 – 31 Dec 2025 | Central Israel, close to farmland, full 3 years available. | Our choice | Decided | Data |
| D-16 | Time zone | Fixed UTC+2 (Israel standard time), no summer time | 6-h blocks stay at 00, 06, 12, 18 local all year. | Our choice | Decided | Data |
| D-17 | Missing data | 0.075% of steps missing. Gaps over 6 h (one, 26.7 h, Jul 2024) filled from the same time on the previous day; shorter gaps interpolated in time; missing rain set to 0. | Keeps the daily temperature cycle. | Our choice | Decided | Data |
| D-18 | Evapotranspiration | Hargreaves as in the paper (eq. 46): e = 0.0023 · RA · √TD · (T + 17.8) mm/day, times 6/24 per step. RA from FAO-56 at 32.0072° N; T = mean temperature of the step. | Same formula as the paper. Gives 5.74 mm/day in summer, close to the ~5–6 mm/day typical for central Israel. | Paper, data check | Decided | Data |
| D-19 | TD in Hargreaves | Annual mean of the daily temperature range per year: 11.33 °C (2023), 11.04 (2024), 11.44 (2025) | The paper defines TD as the annual average daily temperature difference. | Paper | Decided | Data |
| D-20 | Simulator rules | The simulator clips u to [0, 10] mm and always applies the real weather; the controller only sees the forecast. No floor at x = 0. | Matches the paper's closed-loop setup. The missing floor only matters with no irrigation at all. | Our choice | Decided | Model, Limitations |
| D-21 | Tools | Python 3, numpy, pandas, matplotlib, cvxpy (OSQP / CLARABEL for QPs, HIGHS for LPs); Git repo with one branch per task | The paper used cvx in MATLAB; cvxpy is the Python equivalent. | Our choice | Decided | Methods |

## Phase B: controllers

All four controllers are built. The two classic ones are tuned on May–Oct 2023 (simple rule δ = 32.75 mm, C = 2.75 mm; weekly schedule a = 0.045, b = 3.9 mm). Forecasts are synthetic, with level 1 matching real 1–2 day forecasts. The robust MPC uses margins m_k = 0.21–2.69 mm computed from 2023.

| ID | Decision | Choice | Why | Source | Status | Report |
| --- | --- | --- | --- | --- | --- | --- |
| D-22 | Tuning the baselines | Grid search on May–Oct 2023: rule δ = 30–36 mm (step 0.25), C = 0.5–6 mm (step 0.25); weekly a = 0–0.2 (step 0.005), b = 0–12 mm (step 0.1). Pick the least water with zero violations AND all 8 neighbouring grid pairs also safe. Result: rule δ = 32.75, C = 2.75 (1,493 mm); weekly a = 0.045, b = 3.9 (1,617 mm). | The paper's criterion alone picks an isolated point on the edge of the safe region (rule 32.25 / 2.25, weekly 0.05 / 3.8). Those fail on the test years: 3 violations in 2024 (rule) and 11 in 2025 (weekly). The neighbour rule costs 13 mm (rule) and 75 mm (weekly) more and has zero violations in 2024 and 2025. | Paper Sec. VI-B, our choice | Decided | Controllers |
| D-23 | Forecast generator | Forecast = real weather + error, made at every step for the next 8 steps (6–48 h). Temperature error std 1.0 + 1.0·h/48 °C, passed through Hargreaves. Extra relative ET error 8% + 4%·h/48. Errors along one forecast correlated (ρ = 0.9); forecasts from different steps independent. Rain: miss a wet step with probability 0.15 + 0.15·h/48; amount error log-normal (std of log 0.5 + 0.3·h/48); false alarms (probability 0.10 + 0.10·h/48, mean 2 mm) only within 48 h of real rain; 0 ≤ p ≤ 50 mm. Every size is multiplied by the error level L (0 = perfect, 1 = typical, 2 = poor). Fixed seed per run. | Level 1 gives 9% ET error at 6 h and 12% at 48 h, matching real ET forecasts in a Mediterranean climate (0.70 mm/day RMSE 1 day ahead, California study, ≈ 12% of our summer ET). Temperature noise alone gives only ~4% ET error, hence the extra ET term. False alarms limited to rainy periods. Rain error sizes are our assumption. | Literature, our choice | Proposed | Forecasts |
| D-24 | Computing the margin m_k | e_k = Σ A^(k−1−i)·w(i) along every 8-step forecast of May–Oct 2023; m_k = 95th percentile of −e_k (drier than planned), k = 1..8, pooled over 10 forecast seeds (0–9). Test runs use other seeds (100+). Level 1 result: m = 0.21, 0.47, 0.78, 1.18, 1.56, 1.90, 2.24, 2.69 mm. | e_k depends only on the forecast errors, not on the plan, so no CEMPC run is needed. Separate seeds keep calibration and test forecasts independent. Result on 2024–2025: 0.03–0.05% violations (CEMPC 35%) for 23 mm more water. | Professor email 2, our choice | Decided | Controllers |
| D-25 | QP solver | cvxpy with CLARABEL; the problem is built once with parameters (x, forecast) and re-solved every step. If a step has no solution, water u_max = 10 mm (never needed so far). | OSQP and CLARABEL gave identical results (to 0.01 mm); CLARABEL is an interior-point solver that meets the constraints almost exactly and was slightly faster (~1 s per season). | Our choice, test | Decided | Methods |
| D-31 | Counting a violation | A step counts as a violation if x ends below 30 mm by more than 10⁻⁶ mm. | CEMPC plans x exactly at 30 mm; solver round-off of ~10⁻⁸ mm must not count as a violation. | Our choice | Decided | Evaluation |

## Addition 1: forecast quality

| ID | Decision | Choice | Why | Source | Status | Report |
| --- | --- | --- | --- | --- | --- | --- |
| D-27 | Seasons for Addition 1 | Run the forecast-quality sweep on May–Oct AND on the whole year (2 Jan – 31 Dec). Step 1 (reproduction) and the baseline tuning stay May–Oct only. | The paper gives no reason for May–Oct; most likely Iowa's growing season. In Israel May–Oct has only 14–33 mm of rain, so forecast errors there are almost only evaporation errors. Winter (390–620 mm/year) is where a rain forecast lets the MPC skip watering. Comparing the two seasons is itself a result. Limitation: the model has no upper limit on soil water, so winter peaks reach 100–138 mm. | Our choice | Decided | Add. 1, Limitations |

## Open decisions

| ID | Decision | Options / notes | Phase | Status |
| --- | --- | --- | --- | --- |
| D-26 | Forecast error levels and seeds | Which levels from perfect to poor, and how many seeds per level | D | Open |
| D-28 | Night evapotranspiration | Hargreaves per step gives almost the same ET at night as by day. Keep it, or shift ET toward daytime. | E | Open |
| D-29 | R_day / R_night values | The ratios to sweep, e.g. 1, 2, 5, 10, 100 | E | Open |
| D-30 | Report deadline and format | Ask the professor | F | Open |

## Change history

| Date | ID | Change |
| --- | --- | --- |
| 2026-12-05 | D-12 | x0 changed from a fixed 40 mm to a value computed from an April warm-up (31.7–33.8 mm). |
| 2026-12-05 | D-10 – D-30 | Log created. Phase A decisions added; D-10 to D-12 set as defaults to confirm. |
| Nov 2026 | D-08 | Lifting changed from 2 steps to 4 steps (one day of 6-h steps), after the professor's feedback. |
| Nov 2026 | D-04 | Evaluation by total water Σu added; cost stays Σu² (professor email 2). |
| Nov 2026 | D-06 | Robust MPC defined as the safety margin m(k) instead of the paper's machine-learning method. |
