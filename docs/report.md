# MPC in Irrigation Systems – Project Report

> Snapshot of the live report doc (https://claude.ai/artifact/EQPdoAdN9XZBYm2H2uEvvv), 5 Dec 2026.
> The live doc is the master copy; this file is refreshed when sections are finished.

Roi Yanai, Maya Ran Bashusha · Linear MPC course, Tel Aviv University · Lecturer: Rami Kats

## 1. Introduction

Agriculture uses most of the fresh water in dry countries, and in Israel almost every summer crop depends on irrigation. An irrigation controller has two goals that pull against each other: keep the soil wet enough that the crop is never stressed, and use as little water as possible.

The usual practice is a fixed schedule or a simple threshold rule. Neither looks ahead: a schedule waters on time even before rain, and a threshold rule reacts only after the soil has dried. Model predictive control (MPC) fits the problem well. The soil water balance is close to linear, the limits (minimum soil water, maximum irrigation per step) are hard constraints, and the main disturbance, the weather, comes with a forecast.

This project starts from Shang et al., who applied MPC with weather forecasts to irrigation in Iowa (Section 2). We:

1. **Reproduce** the paper's four controllers on Israeli weather (Bet Dagan, 2023–2025), over the whole year including the rainy season, and check whether the paper's ranking holds (Sections 3–5). A second run on May–Oct, the paper's months, allows a direct comparison.
2. **Addition 1:** change the disturbance, by measuring how forecast quality changes the value of MPC (Section 6).
3. **Addition 2:** change the cost, by weighting irrigation by time of day so that the MPC prefers watering at night, which needs a lifted model (Section 7).

Every modelling choice and its reason is listed in our decision log; the main ones are given in the text.

## 2. The source paper

C. Shang, W.-H. Chen, A. D. Stroock and F. You, "Robust Model Predictive Control of Irrigation Systems with Active Uncertainty Learning and Data Analytics," IEEE Transactions on Control Systems Technology (arXiv:1810.05947). The paper controls irrigation of a grass field with MPC and weather forecasts, on real weather from Des Moines, Iowa, and proposes a data-driven robust MPC (DDRMPC).

### 2.1 Plant model

The soil is one tank: a first-order water balance of the root zone.

$$x_{k+1} = (1-c)\,x_k + u_k - e_k + p_k = (1-c)\,x_k + u_k + v_k + w_k$$

- **State x:** water in the root zone [mm]. **Input u:** irrigation per step [mm].
- **Disturbances:** evapotranspiration e and rain p. Each is split into a known forecast and an unknown error, so v = p̂ − ê is the forecast net water and w = (p − p̂) − (e − ê) is the forecast error.
- **Loss term c:** runoff and deep percolation are taken as proportional to x. The paper identifies c = 0.025 per step from data, with sampling time Δt = 6 h.
- **Evapotranspiration:** Hargreaves' formula with the parameter for Alta fescue grass (Γ = 0.0023), driven by forecast temperature.

### 2.2 Constraints

- **Soil water:** x ≥ x_min = 30 mm at every predicted step, to avoid crop stress. This is the active constraint: every controller that saves water runs close to it.
- **Irrigation:** 0 ≤ u ≤ u_max = 10 mm per step, the capacity of the system. The upper limit is rarely reached.

### 2.3 Cost and horizon

- **Cost:** Σ u_k² over the horizon, with no state term and no terminal cost. The paper's only stated reason is "minimizing water usage by penalizing large values of u".
- **Horizon:** H = 8 steps = 48 h, set by the length of the available forecasts. The paper notes that the horizon "could be several days or several weeks depending on the forecast model".
- **Robust MPC:** DDRMPC learns uncertainty sets for the forecast errors from historical data (support vector clustering for evapotranspiration, a conditional set for rain) and uses affine decision rules. We replace it with a simpler safety margin (Section 4.4).

### 2.4 What MPC gained

May–Oct 2017 in Iowa, controllers tuned on 2016 (paper Tables I and III):

| Controller | Water [mm] | vs. simple rule | Steps below 30 mm |
| --- | --- | --- | --- |
| Weekly schedule (open loop) | 1,403 | +59% | 0% |
| Simple rule | 882 | — | 0% |
| DDRMPC | 856 | −2.9% | 0% |
| CEMPC | 840 | −4.7% | 15% |

The headline is 40% less water than the tuned weekly schedule. Against the tuned simple rule the gain is 2.9%. CEMPC, which trusts the forecast, uses the least water but violates the limit on 15% of steps.

### 2.5 What the paper did not do

- **One climate and one forecast quality.** All results use Iowa weather and the forecasts available there. How much of the gain depends on forecast accuracy is not measured. This gap leads to our Addition 1.
- **The cost treats every hour the same.** Watering at noon and at night cost the same, although daytime watering loses more to evaporation and wind, and water pricing can depend on the time of day. This gap leads to our Addition 2.
- **Future work listed by the authors:** economic and environmental indices in the objective and constraints, and tree crops.

## 3. Model and data

We keep the paper's model, limits and horizon unchanged (c = 0.025, Δt = 6 h, x_min = 30 mm, u_max = 10 mm, H = 8) and replace only the weather. Keeping the model makes our results directly comparable with the paper; the price is that c and x_min come from Iowa soil (Section 8).

### 3.1 Weather data

- **Source:** Israel Meteorological Service, Bet Dagan station (central coastal plain), 10-min records from 2 Jan 2023 to 31 Dec 2025: temperature, min/max temperature, humidity, wind and rain.
- **Cleaning:** 118 of 157,707 time steps (0.075%) were missing, and a few hundred readings were marked invalid. The one long gap (26.7 h, July 2024) was filled with the same hours of the previous day, to keep the daily temperature cycle; shorter gaps were interpolated in time, and missing rain was set to 0.
- **Time:** fixed local standard time (UTC+2), so the 6-h steps always start at 00, 06, 12 and 18.
- **Aggregation:** rain is summed and temperature averaged over each 6-h step.

### 3.2 Evapotranspiration

As in the paper, evapotranspiration comes from Hargreaves' formula, scaled to one 6-h step:

$$e_k = 0.0023 \cdot R_a \cdot \sqrt{T_D}\,(T_k + 17.8) \cdot \tfrac{6}{24}$$

R_a is extraterrestrial radiation (FAO-56, latitude 32.0° N) in mm/day, T_k the mean temperature of the step, and T_D the annual mean daily temperature range (11.33, 11.04 and 11.44 °C for 2023–2025). The result, 5.7 mm/day in June–August, is in the usual range for central Israel.

### 3.3 Season and data split

- **Main season: the whole year,** 2 Jan – 31 Dec (1,456 steps). It includes the rainy season (November–April), where a rain forecast can save water, which is the paper's central idea.
- **Secondary: 1 May – 31 Oct** (736 steps), the paper's months, for a direct comparison with the paper's numbers.
- **Split:** all tuning (baseline settings, robust margins) uses 2023; 2024 and 2025 are test years and are never used for tuning, as the paper tuned on 2016 and tested on 2017.

| Year | Rain, whole year [mm] | ET, whole year [mm] | Rain, May–Oct [mm] | ET, May–Oct [mm] | Use |
| --- | --- | --- | --- | --- | --- |
| 2023 | 466 | 1,437 | 33 | 936 | Tuning |
| 2024 | 617 | 1,435 | 14 | 930 | Test |
| 2025 | 386 | 1,447 | 17 | 937 | Test |

About 95% of the rain falls in November–April, two-thirds of it in December–February; May–Oct is almost rainless. Iowa's May–Oct season is rainy, so for the paper's central idea the Israeli whole year is closer to the paper's conditions than the Israeli summer. We therefore make the whole year the main measurement, and accept that its months do not match the paper's.

### 3.4 Initial soil water

The paper does not give x₀.

- **Whole year:** x₀ = 40 mm on 2 January. There is no earlier data for 2023, and in January the soil is moist after winter rain; the effect of x₀ fades within weeks (about half of it is left after one week).
- **May–Oct:** we simulate April of the same year with the simple rule, starting from 30 mm, and take the soil water on 1 May: 32.4, 31.7 and 33.8 mm for 2023–2025. Starting April at 60 mm changes x₀ by at most 2.3 mm, and x₀ = 30 vs. 60 mm changes the season's water by 1.6%.

### 3.5 Simulation and evaluation

At every step the controller sees the measured x and a 48-h forecast and returns u, which is limited to [0, 10] mm. The simulator then applies the real weather, never the forecast. Controllers are compared by:

- **Total water** Σu over the season, the real goal (not the MPC cost Σu²).
- **Violations:** the share of steps that end below 30 mm (by more than 10⁻⁶ mm, to ignore solver round-off), and the worst deficit.
- **Drainage loss** Σ c·x, and the number of irrigation steps.

## 4. Controllers and forecasts

We implement the paper's four controllers and one extension. The two classic ones are re-tuned for Israeli weather with the paper's procedure; the three MPCs share one optimization problem and differ only in the safety margin (none, fixed, or rain-aware).

### 4.1 Weekly schedule and simple rule

- **Weekly schedule (open loop):** at the start of each week (28 steps) set u = max(b − a·x, 0) and keep it for the whole week.
- **Simple rule (closed loop):** water C mm in a step if x ≤ δ, otherwise nothing.

The paper's settings (a = 0.07, b = 6.4; δ = 33, C = 3) were tuned for Iowa. On our whole-year data the weekly schedule with them uses about 3,220 mm in 2023 and still drops below 30 mm in 2023 and 2025. We therefore repeat the paper's tuning on 2023, separately for each season: a grid search (δ = 30–36 mm and C = 0.5–6 mm in steps of 0.25; a = 0–0.2 in steps of 0.005 and b = 0–12 mm in steps of 0.1) that keeps the setting with the least water and zero violations.

We add one condition to the paper's criterion: all 8 neighbouring grid settings must also be safe. The cheapest safe setting always lies on the edge of the safe region. In May–Oct it was an isolated point, safe in 2023 only by chance (δ = 32.25, C = 2.25; a = 0.05, b = 3.8), and it failed on the test years (3 violations in 2024 for the rule, 11 in 2025 for the weekly schedule). Over the whole year the edge settings (δ = 32.5, C = 2.25; a = 0.03, b = 3.2) stayed safe in the test years; there the neighbour condition costs 12 mm (rule) and 241 mm (weekly, 9%). We keep the same rule for both seasons, so the weekly schedule's gap to the rule on the whole year is up to about 10 points larger than with the paper's criterion (Section 5.4).

| Controller | Paper (Iowa) | Ours, whole year 2023 | Ours, May–Oct 2023 |
| --- | --- | --- | --- |
| Weekly schedule | a = 0.07, b = 6.4 mm | a = 0.025, b = 3.3 mm (2,904 mm) | a = 0.045, b = 3.9 mm (1,617 mm) |
| Simple rule | δ = 33 mm, C = 3 mm | δ = 32.75 mm, C = 2.5 mm (2,255 mm) | δ = 32.75 mm, C = 2.75 mm (1,493 mm) |

Total water over each tuning grid, whole year 2023 (grey: soil falls below 30 mm; circle: chosen setting; cross: the paper's criterion alone):

![Tuning grids for the simple rule and the weekly schedule, whole year 2023](../figures/tuning_baselines_year.png)

### 4.2 Forecast generator

Archived Israeli forecasts were not available, so we generate them: at every step, a forecast for the next 8 steps (6–48 h ahead) = real weather + controlled error. This also gives the error-level knob that Addition 1 needs.

- **Temperature:** error with standard deviation 1.0 + 1.0·h/48 °C at lead time h (1.1 °C at 6 h, 2.0 °C at 48 h), passed through Hargreaves.
- **Extra evaporation error:** a relative error of 8% + 4%·h/48. Temperature noise alone changes Hargreaves evapotranspiration by only about 4%, while real evapotranspiration forecasts in a Mediterranean climate have an RMSE of 0.70 mm/day one day ahead (Peddinti, California), about 12% of our summer evapotranspiration. The extra term stands for what Hargreaves does not see: clouds, wind and humidity.
- **Rain:** a real wet step is missed with probability 0.15 + 0.15·h/48; otherwise its amount gets a log-normal error. False alarms (probability 0.10 + 0.10·h/48, mean 2 mm) occur only within 48 h of real rain, because summer forecasts in Israel rarely invent rain out of nowhere. Forecast rain stays between 0 and 50 mm. The rain error sizes are our own assumption.
- **Structure:** errors along one forecast are correlated (ρ = 0.9 between consecutive steps); forecasts issued at different times are independent.
- **Level:** every error size is multiplied by a level L. L = 0 is a perfect forecast, L = 1 matches real 1–2 day forecasts (9% evaporation error at 6 h, 12% at 48 h), L = 2 is a poor forecast. Each run uses a fixed random seed.

Evapotranspiration forecast error by lead time (left) and the 5–95% band of the accumulated drier-than-planned error (right), for three levels, whole year 2023:

![Forecast errors by lead time and level, whole year](../figures/forecast_errors_year.png)

### 4.3 CEMPC

At every step, with measured x and forecast v̂, CEMPC solves

$$\min_{u_0,\dots,u_{H-1}} \sum_{i=0}^{H-1} u_i^2 \quad \text{s.t.} \quad x_{i+1} = (1-c)\,x_i + u_i + \hat v_i,\; x_0 = x,\; x_{i+1} \ge x_{\min},\; 0 \le u_i \le u_{\max}$$

and applies only u₀ (receding horizon). It plans as if the forecast error w were zero, which is why the paper calls it certainty-equivalent. The QP is built once in cvxpy with the state and forecast as parameters and is solved with CLARABEL at every step, about 1 s per season. If a step had no solution the controller would water u_max; this never happened.

**Check:** with a perfect forecast CEMPC has zero violations and uses 2,180 mm over 2023, only 0.4% more than the best possible schedule (2,171 mm, by a linear program that knows the whole year in advance); in May–Oct the gap is 0.6%.

### 4.4 Robust MPC: safety margin

Instead of the paper's learned uncertainty sets, we tighten the soil constraint by a margin that grows along the horizon:

$$x_{i} \ge x_{\min} + m_i, \qquad i = 1,\dots,H$$

If a plan is applied unchanged, the real state after i steps differs from the planned one by the accumulated forecast error

$$e_i = \sum_{j=0}^{i-1} (1-c)^{\,i-1-j}\, w_j$$

which does not depend on u. So m_i is read directly from forecasts: the 95th percentile of −e_i (drier than planned) over every 8-step forecast of May–Oct 2023, pooled over 10 forecast seeds. This is a constraint-tightening approximation of a 95% chance constraint, one step at a time. Test runs use different seeds, so the margin is never tested on its own forecasts.

Whole year, level 1: m = 0.24, 0.99, 1.86, 2.39, 2.98, 3.65, 4.06 and 4.52 mm for 6 to 48 h ahead (May–Oct: 0.21 to 2.69 mm). The whole-year margin is larger because of rain: a forecast rain that does not come, or comes smaller, leaves the soil much drier than planned. For Addition 1 the margins are recomputed at every forecast-error level.

### 4.5 Rain-aware robust MPC (our extension)

The fixed margin is the same at every step, so the large rain-driven margin is also applied on dry days, when the forecast error is small. Following the paper's own idea of a rain uncertainty set that depends on the forecast value, we compute two margins from the same 2023 forecasts, with the same 95th percentile: m_rain from forecasts that contain rain within 48 h (any step > 0.1 mm, 29.5% of the forecasts) and m_dry from all others. At every step the controller picks one according to the current forecast.

Whole year, level 1: m_rain = 2.52 to 8.88 mm and m_dry = 0.17 to 1.33 mm. This version was added after the proposal; the fixed margin remains the approved robust MPC, and both are reported.

Fixed and rain-aware margins (left) and one week in July 2024 (right), whole year:

![Safety margins and one week of soil water](../figures/rmpc_margin_year.png)

## 5. Step 1 results: reproduction

Over the whole year the weekly schedule uses 28% more water than the simple rule and CEMPC 3.2% less, the same direction as in the paper. The robust MPC with the approved fixed margin is safe but uses 1.1% more water than the simple rule; with our rain-aware margin it is safe and uses 0.25% less, which restores the paper's ranking. In May–Oct both robust MPCs beat the rule, with smaller gains for the weekly schedule.

### 5.1 Whole year (main result)

Means of 2024 and 2025 (test years), typical forecast (level 1); the MPC results are also averaged over 5 forecast seeds.

| Controller | Water [mm] | vs. simple rule | Steps below 30 mm | Worst deficit [mm] | Drainage loss [mm] | Paper: water (vs. rule) | Paper: below 30 mm |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Weekly schedule | 2,936 | +27.8% | 0% | 0 | 1,914 | 1,403 (+59%) | 0% |
| Simple rule | 2,298 | — | 0% | 0 | 1,311 | 882 | 0% |
| Robust MPC, fixed margin | 2,324 | +1.1% | 0.02% | 0.89 | 1,339 | 856 (−2.9%) | 0% |
| Robust MPC, rain-aware | 2,292 | −0.25% | 0.15% | 0.12 | 1,305 | — | — |
| CEMPC | 2,224 | −3.2% | 27% | 2.06 | 1,240 | 840 (−4.7%) | 15% |
| Best possible (perfect knowledge) | 2,216 | −3.5% | 0% | 0 | — | — | — |

Water use (left) and share of steps below 30 mm (right), whole year, mean of the test years:

![Water use and safety per controller, whole year](../figures/phase_c_overview_year.png)

### 5.2 Behaviour over the year

In winter, storms raise the soil to 100–165 mm and every closed-loop controller stops watering until it drains back to the limit. Irrigation is still needed between storms, even in January, because the model's drainage term removes about 3 mm/day at 30 mm, as much as winter evaporation. The weekly schedule cannot react within a week: it keeps watering after storms and holds the soil far above the limit all year, losing the most water to drainage. The simple rule zig-zags between about 31 and 33 mm. The fixed-margin robust MPC holds the soil about 2.5–3 mm above the limit in summer, the rain-aware one about 0.5 mm, and CEMPC exactly at 30 mm.

Irrigation per month, whole year, mean of the test years:

![Monthly irrigation per controller, whole year](../figures/phase_c_monthly_year.png)

Soil water over 2024 (test year, typical forecast), one panel per controller:

![Soil water over 2024 for the five controllers](../figures/phase_c_soil_2024_year.png)

### 5.3 May–Oct (the paper's months)

Same controllers, tuned and evaluated on May–Oct only; means of 2024 and 2025.

| Controller | Water [mm] | vs. simple rule | Steps below 30 mm | Worst deficit [mm] |
| --- | --- | --- | --- | --- |
| Weekly schedule | 1,626 | +7.8% | 0% | 0 |
| Simple rule | 1,508 | — | 0% | 0 |
| Robust MPC, fixed margin | 1,493 | −1.0% | 0.04% | 0.48 |
| Robust MPC, rain-aware | 1,486 | −1.5% | 0.30% | 0.11 |
| CEMPC | 1,470 | −2.5% | 35% | 1.54 |
| Best possible (perfect knowledge) | 1,468 | −2.7% | 0% | 0 |

![Water use and safety per controller, May–Oct](../figures/phase_c_overview_dry.png)

### 5.4 Comparison with the paper

1. **Ranking.** With the rain-aware margin the water ranking is the paper's in both seasons (CEMPC < robust MPC < simple rule < weekly schedule), and only CEMPC violates the limit. With the approved fixed margin the ranking holds in May–Oct but not over the whole year, where the robust MPC uses 1.1% more than the rule.
2. **Rain makes the schedule costly.** The weekly schedule uses 28% more than the rule over the whole year but only 8% more in the dry May–Oct (paper: 59%). With the paper's exact tuning criterion the whole-year gap would be about 16% (Section 4.1).
3. **The room for any controller is small, even with rain.** A controller that knows the whole year in advance saves only 3.5% against the simple rule (2.7% in May–Oct); the paper's CEMPC saved 4.7%. The simple rule is closed loop: after rain the soil is above the threshold and it stops by itself. What is left for MPC is to skip the last waterings before rain and to hold the soil exactly at the limit.
4. **The margin must follow the rain.** A fixed margin sized by rain-forecast errors (4.5 mm at 48 h) costs 100 mm per year over CEMPC, more than the whole possible saving. The rain-aware margin cuts this to 68 mm, keeps violations at 0.15% (far below the 5% design), and is the same lesson as the paper's forecast-dependent rain uncertainty set.
5. **CEMPC fails more often than in Iowa** (27% of steps over the whole year, 35% in May–Oct, vs. 15%), but by small amounts (at most 2.1 mm). Its plan sits on the limit almost all the time.
6. **Totals are higher than in Iowa** (about 2,300 mm per year, 1,500 mm in May–Oct, vs. 880 mm), because the Israeli climate is hotter and dry for half the year; all comparisons therefore use percentages.

## 6. Addition 1: forecast quality

*To be written after Phase D.* Plan: sweep the forecast error level from perfect (L = 0) to poor, several seeds per level, with both robust margins (fixed and rain-aware) recomputed at each level. Main run on the whole year, where rain forecasts matter (390–620 mm of rain per year); a second run on May–Oct, where almost only evaporation errors remain. Output: water and violations against forecast error for all five controllers, and the error level at which MPC stops beating the simple rule.

## 7. Addition 2: day/night cost

*To be written after Phase E.* Plan: cost Σ R_k·u_k² with R_day > R_night. Because R changes within a day, the problem is made time-invariant by lifting: one lifted step = one day = 4 × 6 h (day, day, night, night), with the constraint x ≥ 30 at all four inner states. Check: with R_day = R_night the lifted MPC must match the normal MPC. Then sweep R_day/R_night and measure the night share of water, total water and violations.

## 8. Discussion and limitations

*Will be extended after the two additions.*

### 8.1 Cost Σu² versus the goal Σu

The paper minimizes Σu² while the real goal is total water Σu. The squared cost spreads water evenly over the horizon instead of concentrating it, and it makes the problem a strictly convex QP with a unique solution. In our runs the price is small: with a perfect forecast CEMPC (Σu²) uses only 0.6% more water than the best Σu schedule.

### 8.2 Limitations

- **Soil parameters from Iowa.** c = 0.025 and x_min = 30 mm come from the paper. As a rough check, FAO-56 gives a refill point of about 34 mm of plant-available water for cool-season grass with a 0.5 m root zone in sandy loam (assumed soil type, not measured at Bet Dagan), so 30 mm is plausible. Changing x_min would shift all controllers alike.
- **Simple soil model.** The linear model has no upper limit (field capacity) and no floor at x = 0. Over the whole year the missing upper limit lets winter storms raise x to 100–165 mm, where real soil would drain or run off. The drainage term c·x removes about 3 mm/day at the limit, so the model keeps asking for water between winter storms; this affects all controllers alike.
- **Hargreaves evaporation.** It uses temperature only and gives almost the same rate by night as by day, which matters for Addition 2.
- **Synthetic forecasts.** Evaporation error sizes are matched to a published study, but the rain error sizes are our own assumption, and forecasts issued at different times have independent errors. Over the whole year the rain errors drive the robust margin, so this assumption matters more than in May–Oct.
- **Guarantee per step.** The robust margins target 95% per step, not a guarantee over the season; in closed loop the observed rates are far lower (0.02–0.30%).
- **One station, three years.** Results are for Bet Dagan 2023–2025 only.
- **Tuning rule.** Our tuning adds a neighbour condition to the paper's criterion. In May–Oct it prevents test-year violations; over the whole year it costs the weekly schedule 9% more water than the paper's criterion would.
- **Rain-aware margin.** It is our extension and was not part of the approved proposal; the fixed margin remains the approved robust MPC.

## 9. Conclusions

*To be written at the end.* So far: over the Israeli whole year, rain makes a fixed weekly schedule expensive (+28% water), but a well-tuned simple rule is hard to beat: even perfect knowledge saves only 3.5%. A robust MPC with one fixed margin is safe but uses more water than the rule; a margin that depends on whether the forecast shows rain makes it safe and slightly cheaper than the rule, so the margin must follow the rain.

## References

1. C. Shang, W.-H. Chen, A. D. Stroock, F. You, "Robust Model Predictive Control of Irrigation Systems with Active Uncertainty Learning and Data Analytics," IEEE Transactions on Control Systems Technology; [arXiv:1810.05947](https://arxiv.org/abs/1810.05947).
2. G. H. Hargreaves, Z. A. Samani, "Reference crop evapotranspiration from temperature," Applied Engineering in Agriculture, 1985.
3. R. G. Allen, L. S. Pereira, D. Raes, M. Smith, [Crop evapotranspiration, FAO Irrigation and Drainage Paper 56](https://www.fao.org/4/X0490e/x0490e0e.htm), FAO, 1998.
4. S. R. Peddinti, ["Lead-time and cumulative-error evaluation of NBM-derived reference evapotranspiration forecasts using CIMIS records in California"](https://escholarship.org/uc/item/6sb9r80k), UC Davis.
5. Israel Meteorological Service, Bet Dagan station 10-minute data, 2023–2025.
6. S. Diamond, S. Boyd, "CVXPY: A Python-embedded modeling language for convex optimization," JMLR, 2016.
