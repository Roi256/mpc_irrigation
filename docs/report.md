# MPC in Irrigation Systems – Project Report

> Snapshot of the live report doc (https://claude.ai/artifact/EQPdoAdN9XZBYm2H2uEvvv), 5 Dec 2026.
> The live doc is the master copy; this file is refreshed when sections are finished.

Roi Yanai, Maya Ran Bashusha · Linear MPC course, Tel Aviv University · Lecturer: Rami Kats

## 1. Introduction

Agriculture uses most of the fresh water in dry countries, and in Israel almost every summer crop depends on irrigation. An irrigation controller has two goals that pull against each other: keep the soil wet enough that the crop is never stressed, and use as little water as possible.

The usual practice is a fixed schedule or a simple threshold rule. Neither looks ahead: a schedule waters on time even before rain, and a threshold rule reacts only after the soil has dried. Model predictive control (MPC) fits the problem well. The soil water balance is close to linear, the limits (minimum soil water, maximum irrigation per step) are hard constraints, and the main disturbance, the weather, comes with a forecast.

This project starts from Shang et al., who applied MPC with weather forecasts to irrigation in Iowa (Section 2). We:

1. **Reproduce** the paper's four controllers on Israeli weather (Bet Dagan, 2022–2025), over the whole year, and check whether the paper's ranking holds (Sections 3–5). For a like-for-like comparison with the paper we also run the Israeli rainy season (November–April), whose rain is close to that of the paper's Iowa season.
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

- **Source:** Israel Meteorological Service, Bet Dagan station (central coastal plain), 10-min records from 1 Jan 2022 to 31 Dec 2025: temperature, min/max temperature, humidity, wind and rain.
- **Cleaning:** 176 of 210,209 time steps (0.084%) were missing, and a few hundred readings were marked invalid. The one long gap (26.7 h, July 2024) was filled with the same hours of the previous day, to keep the daily temperature cycle; shorter gaps were interpolated in time, and missing rain was set to 0.
- **Time:** fixed local standard time (UTC+2), so the 6-h steps always start at 00, 06, 12 and 18.
- **Aggregation:** rain is summed and temperature averaged over each 6-h step.

### 3.2 Evapotranspiration

As in the paper, evapotranspiration comes from Hargreaves' formula, scaled to one 6-h step:

$$e_k = 0.0023 \cdot R_a \cdot \sqrt{T_D}\,(T_k + 17.8) \cdot \tfrac{6}{24}$$

R_a is extraterrestrial radiation (FAO-56, latitude 32.0° N) in mm/day, T_k the mean temperature of the step, and T_D the annual mean daily temperature range (11.09, 11.32, 11.04 and 11.44 °C for 2022–2025). The result, 5.7 mm/day in June–August, is in the usual range for central Israel.

### 3.3 Seasons and data split

We run three seasons, each labelled by the year in which it ends. All tuning (baseline settings, robust margins) uses the 2023 season; the 2024 and 2025 seasons are test seasons and are never used for tuning, as the paper tuned on 2016 and tested on 2017.

- **Whole year** (1 Jan – 31 Dec, 1,460 steps): the **main result**, the full Israeli picture.
- **Rainy season** (1 Nov – 30 Apr, about 726 steps; e.g. the 2023 season is Nov 2022 – Apr 2023): the **comparison with the paper**. Its rain is close to the paper's season, so it tests the paper's central idea under similar conditions.
- **May–Oct** (736 steps): the paper's calendar months, a short extra comparison of the almost rainless case.

| Season | Rain [mm] (tuning / test / test) | ET [mm] | Role |
| --- | --- | --- | --- |
| Whole year 2023 / 2024 / 2025 | 466 / 617 / 386 | about 1,440 | Main result |
| Rainy season 2022/23 / 2023/24 / 2024/25 | 458 / 565 / 319 | about 500 | Comparison with the paper |
| May–Oct 2023 / 2024 / 2025 | 33 / 14 / 17 | about 935 | Extra comparison |
| Paper: Iowa, May–Oct | about 620 (long-term mean) | — | — |

In rain, the Israeli rainy season (320–565 mm) is close to the paper's May–Oct in Iowa (about 620 mm on average), while the Israeli May–Oct is almost rainless. One difference remains: Iowa's rain falls in a hot summer, Israel's in a cool winter with half the evaporation. Iowa's figure is the sum of the NOAA 1991–2020 monthly normals for Des Moines.

### 3.4 Initial soil water

The paper does not give x₀. Instead of choosing one, we simulate the 30 days before each season with the simple rule, starting from 30 mm, and take the soil water at the season start: December of the previous year for the whole year (47.7, 32.2 and 121.4 mm for 2023–2025; the last after a storm in late December 2024), October for the rainy season (32.2, 31.8, 32.5 mm) and April for May–Oct (32.4, 31.7, 33.8 mm). The choice hardly matters: starting the warm-up at 60 mm instead of 30 changes x₀ by at most 2.3 mm, and x₀ = 30 vs. 60 mm changes a May–Oct season's water by 1.6%.

### 3.5 Simulation and evaluation

At every step the controller sees the measured x and a 48-h forecast and returns u, which is limited to [0, 10] mm. The simulator then applies the real weather, never the forecast. Controllers are compared by:

- **Total water** Σu over the season, the real goal (not the MPC cost Σu²).
- **Violations:** the share of steps that end below 30 mm (by more than 10⁻⁶ mm, to ignore solver round-off), and the worst deficit.
- **Drainage loss** Σ c·x, and the number of irrigation steps.

## 4. Controllers and forecasts

We implement the paper's four controllers. The two classic ones are re-tuned for Israeli weather with the paper's procedure; the two MPCs share one optimization problem and differ only in the safety margin. For the robust MPC we use a rain-aware margin (Section 4.5); the simpler fixed margin of the proposal is kept as a comparison.

### 4.1 Weekly schedule and simple rule

- **Weekly schedule (open loop):** at the start of each week (28 steps) set u = max(b − a·x, 0) and keep it for the whole week.
- **Simple rule (closed loop):** water C mm in a step if x ≤ δ, otherwise nothing.

The paper's settings (a = 0.07, b = 6.4; δ = 33, C = 3) were tuned for Iowa; on our whole-year data the weekly schedule with them uses about 3,220 mm in 2023 and still drops below 30 mm. We therefore repeat the paper's tuning on the 2023 season, separately for each season: a grid search (δ = 30–36 mm and C = 0.5–6 mm in steps of 0.25; a = 0–0.2 in steps of 0.005 and b = 0–12 mm in steps of 0.1) that keeps the setting with the least water and zero violations.

We add one condition to the paper's criterion: all 8 neighbouring grid settings must also be safe, because the cheapest safe setting always lies on the edge of the safe region. Without it, the edge settings fail on the test seasons in two cases: in the rainy season (rule 11 and weekly schedule 25 violations in 2023/24) and for the weekly schedule in May–Oct (2 and 11 violations). With it, only the rainy-season rule shows 3 small violations in 2023/24 (at most 0.3 mm). The price is small for the rule (5–17 mm) and larger for the weekly schedule (75–240 mm, 5–14%), so the weekly schedule's gap to the rule is somewhat larger than with the paper's criterion.

| Controller | Paper (Iowa) | Whole year 2023 | Rainy season 2022/23 | May–Oct 2023 |
| --- | --- | --- | --- | --- |
| Weekly schedule | a = 0.07, b = 6.4 mm | a = 0.025, b = 3.3 mm | a = 0.02, b = 2.8 mm | a = 0.045, b = 3.9 mm |
| Simple rule | δ = 33 mm, C = 3 mm | δ = 32.75 mm, C = 2.75 mm | δ = 32.25 mm, C = 2.25 mm | δ = 32.75 mm, C = 2.75 mm |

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

**Check:** with a perfect forecast CEMPC has zero violations and uses 2,179 mm over 2023, only 0.4% more than the best possible schedule (2,169 mm, by a linear program that knows the whole year in advance); the gap is 0.9% in the 2022/23 rainy season and 0.2% in May–Oct 2023.

### 4.4 Robust MPC: safety margin

Instead of the paper's learned uncertainty sets, we tighten the soil constraint by a margin that grows along the horizon:

$$x_{i} \ge x_{\min} + m_i, \qquad i = 1,\dots,H$$

If a plan is applied unchanged, the real state after i steps differs from the planned one by the accumulated forecast error

$$e_i = \sum_{j=0}^{i-1} (1-c)^{\,i-1-j}\, w_j$$

which does not depend on u. So m_i is read directly from forecasts: the 95th percentile of −e_i (drier than planned) over every 8-step forecast of May–Oct 2023, pooled over 10 forecast seeds. This is a constraint-tightening approximation of a 95% chance constraint, one step at a time. Test runs use different seeds, so the margin is never tested on its own forecasts.

This fixed margin is the robust MPC of our proposal. Whole year, level 1: m = 0.24 to 4.56 mm (6 to 48 h ahead); rainy season 0.51 to 5.95 mm; May–Oct 0.21 to 2.69 mm. It is large wherever it rains: a forecast rain that does not come, or comes smaller, leaves the soil much drier than planned. Because it is the same at every step, this large margin is also applied on dry days, when the forecast error is small.

### 4.5 Rain-aware margin: the project's robust MPC

Following the paper's own idea of a rain uncertainty set that depends on the forecast value, we compute two margins from the same 2023 forecasts, with the same 95th percentile: m_rain from forecasts that contain rain within 48 h (any step > 0.1 mm) and m_dry from all others. At every step the controller picks one according to the current forecast. This is the robust MPC (controller 4) in all results; the fixed margin is reported as a comparison. The change was made after the proposal and is reported to the professor at the progress meeting.

| Season (2023, level 1) | m_rain, 6 h → 48 h [mm] | m_dry, 6 h → 48 h [mm] |
| --- | --- | --- |
| Whole year | 2.32 → 9.24 | 0.17 → 1.30 |
| Rainy season | 2.58 → 9.18 | 0.11 → 0.89 |
| May–Oct | 2.35 → 8.36 | 0.19 → 1.50 |

Rain-aware and fixed margins (left) and one week with rain in April 2024 (right), rainy season. When rain is forecast, the rain-aware MPC keeps the soil higher, as insurance in case the rain does not come:

![Safety margins and one rainy week of soil water](../figures/rmpc_margin_wet.png)

## 5. Step 1 results: reproduction

In the rainy season, the season comparable to the paper's, two of the paper's numbers are reproduced closely: the weekly schedule uses 50% more water than the simple rule (paper 59%) and CEMPC 3.7% less (paper 4.7%). Our robust MPC, however, uses 3.2% more than the rule, where the paper's saved 2.9%. Over the whole year the paper's ranking holds, with small gains.

### 5.1 Whole year (main result)

Means of the 2024 and 2025 test seasons, typical forecast (level 1); the MPC results are also averaged over 5 forecast seeds.

| Controller | Water [mm] | vs. simple rule | Steps below 30 mm | Worst deficit [mm] | Drainage loss [mm] |
| --- | --- | --- | --- | --- | --- |
| Weekly schedule | 2,923 | +27.6% | 0% | 0 | 1,937 |
| Simple rule | 2,291 | — | 0% | 0 | 1,338 |
| Robust MPC | 2,281 | −0.4% | 0.17% | 0.14 | 1,330 |
| CEMPC | 2,211 | −3.5% | 27% | 1.91 | 1,263 |
| Best possible (perfect knowledge) | 2,203 | −3.8% | 0% | 0 | — |

![Water use and safety per controller, whole year](../figures/phase_c_overview_year.png)

In winter, storms raise the soil to 100–165 mm and every closed-loop controller stops watering until it drains back to the limit. Irrigation is still needed between storms, even in January, because the model's drainage term removes about 3 mm/day at 30 mm, as much as winter evaporation. The weekly schedule cannot react within a week: it keeps watering after storms and holds the soil far above the limit, losing the most water to drainage. The simple rule zig-zags between about 31 and 33 mm, the robust MPC stays just above 30 mm on dry days, and CEMPC sits exactly at 30 mm.

Irrigation per month and soil water over 2024 (test season), whole year:

![Monthly irrigation per controller, whole year](../figures/phase_c_monthly_year.png)

![Soil water over 2024 for the four controllers](../figures/phase_c_soil_2024_year.png)

### 5.2 Rainy season: comparison with the paper

Nov–Apr; means of the 2023/24 and 2024/25 test seasons, tuned on 2022/23.

| Controller | Water [mm] | vs. simple rule | Steps below 30 mm | Worst deficit [mm] | Paper: water (vs. rule) | Paper: below 30 mm |
| --- | --- | --- | --- | --- | --- | --- |
| Weekly schedule | 1,160 | +49.7% | 0% | 0 | 1,403 (+59%) | 0% |
| Simple rule | 775 | — | 0.21% | 0.30 | 882 | 0% |
| Robust MPC | 800 | +3.2% | 0.21% | 0.22 | 856 (−2.9%) | 0% |
| CEMPC | 747 | −3.7% | 19% | 1.74 | 840 (−4.7%) | 15% |
| Best possible (perfect knowledge) | 740 | −4.6% | 0% | 0 | — | — |

![Water use and safety per controller, rainy season](../figures/phase_c_overview_wet.png)

![Soil water over the 2023/24 rainy season for the four controllers](../figures/phase_c_soil_2024_wet.png)

### 5.3 May–Oct (the paper's months)

In the almost rainless May–Oct the ranking is the paper's, with small gains: weekly schedule +7.8% vs. the rule, robust MPC −1.5% (0.30% violations), CEMPC −2.5% (35% violations), best possible −2.7% (1,508 mm for the rule). Rain is what gives forecasts, and therefore MPC, something to work with.

![Water use and safety per controller, May–Oct](../figures/phase_c_overview_dry.png)

### 5.4 Fixed margin and margin percentile

The approved fixed-margin robust MPC is safe but costs more water than the rain-aware one in every season: +0.8% vs. the rule over the whole year (rain-aware −0.4%), +5.4% in the rainy season (rain-aware +3.2%), −1.0% in May–Oct (rain-aware −1.5%).

Both margins are set for 95% per step, yet in closed loop the violations stay at 0.2–0.3%, because the MPC re-plans every 6 h and corrects errors long before the full 48-h margin is needed. A lower percentile therefore still meets the 5% design:

| Percentile of the rain-aware margin | Rainy season: vs. rule / violations | Whole year: vs. rule / violations | May–Oct: vs. rule / violations |
| --- | --- | --- | --- |
| 95% (used) | +3.2% / 0.21% | −0.4% / 0.17% | −1.5% / 0.30% |
| 90% | +0.3% / 0.76% | −1.7% / 1.1% | −1.9% / 1.4% |
| 80% | −2.0% / 2.5% | −2.7% / 5.0% | −2.2% / 5.9% |

We keep 95% as agreed in the proposal and report the percentile as a tuning choice the paper's data-driven sets make automatically.

### 5.5 Comparison with the paper

1. **Rain makes the schedule costly.** In the rainy season the weekly schedule uses 50% more than the rule (paper 59%); in May–Oct only 8%.
2. **CEMPC behaves as in the paper.** In the rainy season it saves 3.7% (paper 4.7%) and ends 19% of steps below the limit (paper 15%), by at most 1.7 mm.
3. **The room for any controller is small.** Perfect knowledge saves 4.6% against the rule in the rainy season, 3.8% over the whole year, 2.7% in May–Oct. The simple rule is closed loop: after rain the soil is above the threshold and it stops by itself.
4. **Our simple robust MPC loses where the paper's wins.** In the rainy season a 95% margin is too cautious: when rain is forecast it keeps the soil higher in case the rain does not come, which is the opposite of skipping water before rain. The paper's DDRMPC uses calibrated, forecast-dependent uncertainty sets and saves 2.9%; our margin reaches a similar saving only at the 80th percentile (−2.0%, 2.5% violations). The size of this effect depends on our assumed rain-forecast errors (Section 8).
5. **Totals differ from Iowa** (775 mm in the rainy season, 2,290 mm per year, vs. 882 mm for the paper's rule) because of climate and season length; all comparisons therefore use percentages.

## 6. Addition 1: forecast quality

*To be written after Phase D.* Plan: sweep the forecast error level from perfect (L = 0) to poor, several seeds per level, with the robust margins recomputed at each level. Main run on the whole year; the rainy season as the comparison with the paper; May–Oct briefly, where almost only evaporation errors remain. Output: water and violations against forecast error for the four controllers, and the error level at which MPC stops beating the simple rule.

## 7. Addition 2: day/night cost

*To be written after Phase E.* Plan: cost Σ R_k·u_k² with R_day > R_night. Because R changes within a day, the problem is made time-invariant by lifting: one lifted step = one day = 4 × 6 h (day, day, night, night), with the constraint x ≥ 30 at all four inner states. Check: with R_day = R_night the lifted MPC must match the normal MPC. Then sweep R_day/R_night and measure the night share of water, total water and violations.

## 8. Discussion and limitations

*Will be extended after the two additions.*

### 8.1 Cost Σu² versus the goal Σu

The paper minimizes Σu² while the real goal is total water Σu. The squared cost spreads water evenly over the horizon instead of concentrating it, and it makes the problem a strictly convex QP with a unique solution. In our runs the price is small: with a perfect forecast CEMPC (Σu²) uses only 0.6% more water than the best Σu schedule.

### 8.2 Limitations

- **Soil parameters from Iowa.** c = 0.025 and x_min = 30 mm come from the paper. As a rough check, FAO-56 gives a refill point of about 34 mm of plant-available water for cool-season grass with a 0.5 m root zone in sandy loam (assumed soil type, not measured at Bet Dagan), so 30 mm is plausible. Changing x_min would shift all controllers alike.
- **Simple soil model.** The linear model has no upper limit (field capacity) and no floor at x = 0. In winter the missing upper limit lets storms raise x to 100–165 mm, where real soil would drain or run off. The drainage term c·x removes about 3 mm/day at the limit, so the model keeps asking for water between winter storms; this affects all controllers alike.
- **Hargreaves evaporation.** It uses temperature only and gives almost the same rate by night as by day, which matters for Addition 2.
- **Synthetic forecasts.** Evaporation error sizes are matched to a published study, but the rain error sizes (misses, false alarms, amounts) are our own assumption, and forecasts issued at different times have independent errors. In rainy periods these errors set the robust margin, so the robust MPC's result in the rainy season depends on them.
- **Guarantee per step.** The margins target 95% per step, not a guarantee over the season; in closed loop the observed rates are far lower (0.2–0.3%), so the margin is conservative (Section 5.4).
- **One station, three test seasons per type.** Results are for Bet Dagan 2022–2025 only; the rainy season has two test winters.
- **Tuning rule.** Our tuning adds a neighbour condition to the paper's criterion, which prevents most test-season violations but costs the weekly schedule 5–14% more water.
- **Rain-aware margin.** It replaced the proposal's fixed margin after the proposal; the change is reported to the professor, and the fixed margin is kept as a comparison.

## 9. Conclusions

*To be written at the end.* So far: in the Israeli rainy season, the season comparable to the paper's, the weekly schedule and CEMPC behave as in the paper (+50% and −3.7% water vs. the simple rule; paper +59% and −4.7%). A well-tuned simple rule is hard to beat: even perfect knowledge saves only 3.8% over the whole year and 4.6% in the rainy season. A simple 95% safety margin makes MPC safe but too cautious when rain is forecast; a forecast-dependent and calibrated margin, as in the paper, is needed to turn the forecast into water savings.

## References

1. C. Shang, W.-H. Chen, A. D. Stroock, F. You, "Robust Model Predictive Control of Irrigation Systems with Active Uncertainty Learning and Data Analytics," IEEE Transactions on Control Systems Technology; [arXiv:1810.05947](https://arxiv.org/abs/1810.05947).
2. G. H. Hargreaves, Z. A. Samani, "Reference crop evapotranspiration from temperature," Applied Engineering in Agriculture, 1985.
3. R. G. Allen, L. S. Pereira, D. Raes, M. Smith, [Crop evapotranspiration, FAO Irrigation and Drainage Paper 56](https://www.fao.org/4/X0490e/x0490e0e.htm), FAO, 1998.
4. S. R. Peddinti, ["Lead-time and cumulative-error evaluation of NBM-derived reference evapotranspiration forecasts using CIMIS records in California"](https://escholarship.org/uc/item/6sb9r80k), UC Davis.
5. Israel Meteorological Service, Bet Dagan station 10-minute data, 2022–2025.
6. S. Diamond, S. Boyd, "CVXPY: A Python-embedded modeling language for convex optimization," JMLR, 2016.
7. NOAA 1991–2020 monthly precipitation normals, Des Moines, Iowa, [as listed by Extreme Weather Watch](https://www.extremeweatherwatch.com/cities/des-moines/average-rainfall-by-month).
