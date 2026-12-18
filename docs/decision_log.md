# MPC Irrigation – Decision Log

> Snapshot of the live decision log (https://claude.ai/artifact/XK59vKPfnNfW9LPgTBsZ3e), 18 Dec 2026.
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
| D-06 | Robust MPC | x(k) ≥ 30 + m(k). m(k) = 95th percentile of the accumulated drier-than-planned error e(k) = Σ A^(k−1−i)·w(i), computed on 2023 and recomputed for each forecast-error level. | Simple replacement for the paper's machine-learning sets. It works like a chance constraint, 95% per step. Since 5 Dec 2026 the results use the rain-aware version (D-32); this fixed margin is no longer run (since 7 Dec 2026). | Professor email 2 | Approved | Controllers |
| D-07 | Addition 1 | Synthetic forecasts with controlled error, from perfect to poor. All four controllers run at each level, several random seeds per level. | The paper tested one forecast quality only. | Proposal | Approved | Add. 1 |
| D-08 | Addition 2 | Cost Σ R(k)·u(k)² with R_day > R_night. Keep Δt = 6 h. One lifted step = one day = 4 steps (day, day, night, night), with x ≥ 30 at all 4 inner states. | The cost changes within a day; lifting makes the problem time-invariant again. Two-step lifting was wrong for 6-h steps. | Professor email 2 | Approved | Add. 2 |
| D-09 | Check for Addition 2 | With R_day = R_night the lifted MPC must give the same result as the normal MPC. | Shows the lifting is correct. | Our choice | Decided | Add. 2 |

## Phase A: data, setup and simulator

Three seasons, each labelled by the year it ends in: the whole year (main result), the rainy season Nov–Apr (comparison with the paper) and May–Oct (short extra). All tuning uses the 2023 season and all testing the 2024 and 2025 seasons.

| ID | Decision | Choice | Why | Source | Status | Report |
| --- | --- | --- | --- | --- | --- | --- |
| D-10 | Calibration / test split | Tune baselines and compute m(k) on 2023. Test on 2024 and 2025. | Same idea as the paper (2016 to learn, 2017 to test). Test data never used for tuning. | Professor email 2 | Decided | Evaluation |
| D-11 | Season | Main: the whole year, 1 Jan – 31 Dec (1,460 steps). Comparison with the paper: the rainy season, 1 Nov – 30 Apr (e.g. 2023 = Nov 2022 – Apr 2023). Short extra: 1 May – 31 Oct, the paper's months. Baselines and margins are tuned separately for each season on its 2023 season. | About 95% of Israel's rain falls in Nov–Apr; May–Oct has only 14–33 mm, so it cannot test the paper's central idea (a rain forecast lets MPC skip watering). Iowa's May–Oct is rainy, so the Israeli whole year is closer to the paper's conditions than the Israeli summer. The comparison with the paper is made season to season by rain: the Israeli rainy season has 320–565 mm, close to Iowa's May–Oct (about 620 mm, NOAA 1991–2020 normals). There the weekly schedule costs +50% (paper +59%) and CEMPC saves 3.7% (paper 4.7%). The same time slots as the paper. | Our choice, data check | Decided | Data |
| D-12 | Initial soil water | x0 is computed for each season: simulate the 30 days before the season start with the simple rule (δ = 33, C = 3), starting from 30 mm, and take the soil water at the start. Whole year (December warm-up): 47.7, 32.2, 121.4 mm for 2023–2025 (the last after a late-December storm). Rainy season (October warm-up): 32.2, 31.8, 32.5 mm. May–Oct (April warm-up): 32.4, 31.7, 33.8 mm. | Uses the real weather instead of a number picked by hand. The warm-up start value hardly matters: starting at 60 mm instead of 30 changes x0 by at most 2.3 mm. x0 itself matters little: 30 vs. 60 mm changes a May–Oct season's water by 24 mm (1.6%). | Our choice, data check | Decided | Evaluation |
| D-13 | Metrics | Total water Σu; % of steps ending below 30 mm; worst deficit; drainage loss Σc·x; night share of water; number of irrigation steps | Total water and violations are the paper's two measures; the others explain the results and serve Addition 2. | Proposal, professor email 2 | Decided | Evaluation |
| D-14 | Day and night | Day = 06–18 local (blocks 06–12, 12–18). Night = 18–06 (blocks 18–24, 00–06). | Matches the 6-h grid and the 4-step lifting. | Our choice | Decided | Add. 2 |
| D-15 | Weather data | IMS Bet Dagan station, 10-min records, 1 Jan 2022 – 31 Dec 2025 (2022 added on 5 Dec 2026 for the rainy season 2022/23) | Central Israel, close to farmland, full 3 years available. | Our choice | Decided | Data |
| D-16 | Time zone | Fixed UTC+2 (Israel standard time), no summer time | 6-h blocks stay at 00, 06, 12, 18 local all year. | Our choice | Decided | Data |
| D-17 | Missing data | 0.084% of steps missing (2022–2025). Gaps over 6 h (one, 26.7 h, Jul 2024) filled from the same time on the previous day; shorter gaps interpolated in time; missing rain set to 0. | Keeps the daily temperature cycle. | Our choice | Decided | Data |
| D-18 | Evapotranspiration | Hargreaves as in the paper (eq. 46): e = 0.0023 · RA · √TD · (T + 17.8) mm/day, times 6/24 per step. RA from FAO-56 at 32.0072° N; T = mean temperature of the step. | Same formula as the paper. Gives 5.74 mm/day in summer, close to the ~5–6 mm/day typical for central Israel. | Paper, data check | Decided | Data |
| D-19 | TD in Hargreaves | Annual mean of the daily temperature range per year: 11.09 °C (2022), 11.32 (2023), 11.04 (2024), 11.44 (2025) | The paper defines TD as the annual average daily temperature difference. | Paper | Decided | Data |
| D-20 | Simulator rules | The simulator clips u to [0, 10] mm and always applies the real weather; the controller only sees the forecast. No floor at x = 0. | Matches the paper's closed-loop setup. The missing floor only matters with no irrigation at all. | Our choice | Decided | Model, Limitations |
| D-21 | Tools | Python 3, numpy, pandas, matplotlib, cvxpy (OSQP / CLARABEL for QPs, HIGHS for LPs); Git repo with one branch per task | The paper used cvx in MATLAB; cvxpy is the Python equivalent. | Our choice | Decided | Methods |

## Phase B: controllers

The four controllers are built; the robust MPC uses the rain-aware margin (D-32); the approved fixed margin (D-06) is no longer run. The classic ones are tuned on the 2023 season of each season type. Forecasts are synthetic, with level 1 matching real 1–2 day forecasts.

| ID | Decision | Choice | Why | Source | Status | Report |
| --- | --- | --- | --- | --- | --- | --- |
| D-22 | Tuning the baselines | Grid search on the 2023 season of each season type: rule δ = 30–36 mm (step 0.25), C = 0.5–6 mm (step 0.25); weekly a = 0–0.2 (step 0.005), b = 0–12 mm (step 0.1). Pick the least water with zero violations AND all 8 neighbouring grid pairs also safe. Whole year: rule 32.75 / 2.75, weekly 0.025 / 3.3. Rainy season: rule 32.25 / 2.25, weekly 0.02 / 2.8. May–Oct: rule 32.75 / 2.75, weekly 0.045 / 3.9. | Without the neighbour condition the edge settings fail on the test seasons: rainy season 2023/24 (rule 11, weekly 25 violations) and May–Oct (weekly 2 and 11). With it only the rainy-season rule has 3 small violations (≤ 0.3 mm). Cost: rule 5–17 mm, weekly 75–240 mm (5–14%). | Paper Sec. VI-B, our choice | Decided | Controllers |
| D-23 | Forecast generator | Forecast = real weather + error, made at every step for the next 8 steps (6–48 h). Temperature error std 1.0 + 1.0·h/48 °C, passed through Hargreaves. Extra relative ET error 8% + 4%·h/48. Errors along one forecast correlated (ρ = 0.9); forecasts from different steps independent. Rain: miss a wet step with probability 0.15 + 0.15·h/48; amount error log-normal (std of log 0.5 + 0.3·h/48); false alarms (probability 0.10 + 0.10·h/48, mean 2 mm) only within 48 h of real rain; 0 ≤ p ≤ 50 mm. Every size is multiplied by the error level L (0 = perfect, 1 = typical, 2 = poor). Fixed seed per run. | Level 1 gives 9% ET error at 6 h and 12% at 48 h, matching real ET forecasts in a Mediterranean climate (0.70 mm/day RMSE 1 day ahead, California study). Temperature noise alone gives only ~4% ET error, hence the extra ET term. False alarms limited to rainy periods. Rain error sizes are our assumption; in rainy periods they set the robust margin. | Literature, our choice | Proposed | Forecasts |
| D-24 | Computing the margins | e_k = Σ A^(k−1−i)·w(i) along every 8-step forecast of the 2023 season; margin = 95th percentile of −e_k (drier than planned), k = 1..8, pooled over 10 forecast seeds (0–9). Test runs use other seeds (100+). Fixed margin, level 1: whole year 0.24 → 4.56 mm, rainy season 0.51 → 5.95 mm, May–Oct 0.21 → 2.69 mm. | e_k depends only on the forecast errors, not on the plan, so no CEMPC run is needed. Separate seeds keep calibration and test forecasts independent. | Professor email 2, our choice | Decided | Controllers |
| D-32 | Robust MPC = rain-aware margin | Same percentile, computed separately for forecasts with rain within 48 h (any step > 0.1 mm) and without; at each step the controller uses m_rain or m_dry according to the current forecast. Whole year, level 1: m_rain 2.32 → 9.24 mm, m_dry 0.17 → 1.30 mm. This is controller 4 in all results; the fixed margin (D-06) is no longer run; in the test seasons it used 0.5–2.1% more water than the rain-aware margin. To be reported at the progress meeting. | The fixed margin applies the rain-driven margin also on dry days. Conditioning on the forecast follows the paper's forecast-dependent rain set. Test seasons vs. the rule: whole year −0.4% (fixed +0.8%), rainy season +3.2% (fixed +5.4%), May–Oct −1.5% (fixed −1.0%). The professor does not object to the change. | Our choice, professor | Decided | Controllers |
| D-33 | Margin percentile | Keep 95% as agreed, fixed in advance as in the paper. The report mentions the closed-loop conservatism in one paragraph (80th percentile: −2.0% water, 2.5% violations in the rainy season); no percentile sweep figure, and no question to the professor. | In closed loop the 95% margin gives only 0.2–0.3% violations, because the MPC re-plans every 6 h. Lowering it would save a little water at the cost of violations, would still not match the paper (−2.9% with 0%), and choosing it from test results would be tuning on the test data. The paper also fixed ε = 0.05 in advance. | Our choice | Decided | Results, Discussion |
| D-25 | QP solver | cvxpy with CLARABEL; the problem is built once with parameters (x, forecast, margin) and re-solved every step. If a step has no solution, water u_max = 10 mm (never needed so far). | OSQP and CLARABEL gave identical results (to 0.01 mm); CLARABEL meets the constraints almost exactly and was slightly faster. | Our choice, test | Decided | Methods |
| D-31 | Counting a violation | A step counts as a violation if x ends below 30 mm by more than 10⁻⁶ mm. | CEMPC plans x exactly at 30 mm; solver round-off of ~10⁻⁸ mm must not count as a violation. | Our choice | Decided | Evaluation |

## Addition 1: forecast quality

Addition 1 follows the season structure: whole year first, the rainy season as the paper comparison, May–Oct briefly.

| ID | Decision | Choice | Why | Source | Status | Report |
| --- | --- | --- | --- | --- | --- | --- |
| D-27 | Seasons for Addition 1 | Main run on the whole year, comparison on the rainy season (Nov–Apr), short run on May–Oct; four controllers, margins recomputed at each forecast-error level. | Rain forecasts matter only where it rains: the rainy season tests the paper's idea under similar rain, the whole year gives the Israeli picture, May–Oct shows the near-rainless case. Limitation: the model has no upper limit on soil water, so winter peaks reach 100–165 mm. | Our choice | Decided | Add. 1, Limitations |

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
| 2026-12-18 | D-12 | Initial soil water (30-day warm-up) confirmed by both of us: Proposed → Decided. |
| 2026-12-07 | D-06, D-32 | Fixed-margin robust MPC removed from the runs, figures and report; only the rain-aware robust MPC remains. |
| 2026-12-05 | D-11, D-15, D-22, D-24, D-27 | Rainy season (Nov–Apr) added as the comparison with the paper; 2022 data added; May–Oct reduced to a short extra; baselines and margins re-tuned per season. |
| 2026-12-05 | D-32, D-06, D-33 | Robust MPC changed to the rain-aware margin; fixed margin kept as a comparison; 95% percentile kept; closed-loop conservatism mentioned in one paragraph. |
| 2026-12-05 | D-12 | x0 from a 30-day warm-up before every season (whole year: December; rainy season: October; May–Oct: April). |
| 2026-12-05 | D-11, D-22, D-24, D-27 | Main season changed from May–Oct to the whole year. |
| 2026-12-05 | D-10 – D-30 | Log created. Phase A decisions added; D-10 to D-12 set as defaults to confirm. |
| Nov 2026 | D-08 | Lifting changed from 2 steps to 4 steps (one day of 6-h steps), after the professor's feedback. |
| Nov 2026 | D-04 | Evaluation by total water Σu added; cost stays Σu² (professor email 2). |
| Nov 2026 | D-06 | Robust MPC defined as the safety margin m(k) instead of the paper's machine-learning method. |
