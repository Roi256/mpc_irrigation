# MPC in Irrigation Systems – Project Report

> Snapshot of the live report doc (https://claude.ai/artifact/EQPdoAdN9XZBYm2H2uEvvv), 5 Dec 2026.
> The live doc is the master copy; this file is refreshed when sections are finished.

Roi Yanai, Maya Ran Bashusha · Linear MPC course, Tel Aviv University · Lecturer: Rami Kats

## 1. Introduction

Agriculture uses most of the fresh water in dry countries, and in Israel almost every summer crop depends on irrigation. An irrigation controller has two goals that pull against each other: keep the soil wet enough that the crop is never stressed, and use as little water as possible.

The usual practice is a fixed schedule or a simple threshold rule. Neither looks ahead: a schedule waters on time even before rain, and a threshold rule reacts only after the soil has dried. Model predictive control (MPC) fits the problem well. The soil water balance is close to linear, the limits (minimum soil water, maximum irrigation per step) are hard constraints, and the main disturbance, the weather, comes with a forecast.

This project starts from Shang et al., who applied MPC with weather forecasts to irrigation in Iowa (Section 2). We:

1. **Reproduce** the paper's four controllers on Israeli weather (Bet Dagan, 2023–2025) and check that the paper's ranking holds (Sections 3–5).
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

- **Season:** 1 May – 31 Oct (736 steps), the paper's season and Israel's irrigation season.
- **Split:** all tuning (baseline settings, robust margin) uses 2023; 2024 and 2025 are test years and are never used for tuning, as the paper tuned on 2016 and tested on 2017.

| Year | Rain May–Oct [mm] | ET May–Oct [mm] | Mean T [°C] | Rain whole year [mm] | Use |
| --- | --- | --- | --- | --- | --- |
| 2023 | 33 | 936 | 26.4 | 466 | Tuning |
| 2024 | 14 | 930 | 26.7 | 617 | Test |
| 2025 | 17 | 937 | 26.2 | 386 | Test |

The season is almost rainless: 14–33 mm against about 930 mm of evapotranspiration. Iowa's season has frequent rain, which matters for every result below.

### 3.4 Initial soil water

The paper does not give x₀. Instead of choosing one, we simulate April of the same year with the simple rule, starting from 30 mm, and take the soil water on 1 May: 32.4, 31.7 and 33.8 mm for 2023–2025. The choice hardly matters: starting April at 60 mm changes x₀ by at most 2.3 mm, and x₀ = 30 vs. 60 mm changes the season's water by 1.6%.

### 3.5 Simulation and evaluation

At every step the controller sees the measured x and a 48-h forecast and returns u, which is limited to [0, 10] mm. The simulator then applies the real weather, never the forecast. Controllers are compared by:

- **Total water** Σu over the season, the real goal (not the MPC cost Σu²).
- **Violations:** the share of steps that end below 30 mm (by more than 10⁻⁶ mm, to ignore solver round-off), and the worst deficit.
- **Drainage loss** Σ c·x, and the number of irrigation steps.

## 4. Controllers and forecasts

We implement the paper's four controllers. The two classic ones are re-tuned for Israeli weather with the paper's procedure; the two MPCs share one optimization problem and differ only in a safety margin.

### 4.1 Weekly schedule and simple rule

- **Weekly schedule (open loop):** at the start of each week (28 steps) set u = max(b − a·x, 0) and keep it for the whole week.
- **Simple rule (closed loop):** water C mm in a step if x ≤ δ, otherwise nothing.

The paper's settings (a = 0.07, b = 6.4; δ = 33, C = 3) were tuned for Iowa. With them the weekly schedule uses about 1,940 mm per season on our data and still drops below 30 mm in 2024 and 2025. We therefore repeat the paper's tuning on May–Oct 2023: a grid search (δ = 30–36 mm and C = 0.5–6 mm in steps of 0.25; a = 0–0.2 in steps of 0.005 and b = 0–12 mm in steps of 0.1) that keeps the setting with the least water and zero violations.

We add one condition to the paper's criterion: all 8 neighbouring grid settings must also be safe. The cheapest safe setting always lies on the edge of the safe region, and on our data it was an isolated point, safe in 2023 only by chance (δ = 32.25, C = 2.25; a = 0.05, b = 3.8). Those settings fail on the test years, with 3 violations in 2024 (rule) and 11 in 2025 (weekly). The neighbour condition costs 13 mm (rule) and 75 mm (weekly) more water and has no violations in either test year.

| Controller | Paper (Iowa) | Ours (Bet Dagan 2023) | Water 2023 [mm] |
| --- | --- | --- | --- |
| Weekly schedule | a = 0.07, b = 6.4 mm | a = 0.045, b = 3.9 mm | 1,617 |
| Simple rule | δ = 33 mm, C = 3 mm | δ = 32.75 mm, C = 2.75 mm | 1,493 |

Total water over each tuning grid, May–Oct 2023 (grey: soil falls below 30 mm; circle: chosen setting; cross: the paper's criterion alone):

![Tuning grids for the simple rule and the weekly schedule](../figures/tuning_baselines.png)

### 4.2 Forecast generator

Archived Israeli forecasts were not available, so we generate them: at every step, a forecast for the next 8 steps (6–48 h ahead) = real weather + controlled error. This also gives the error-level knob that Addition 1 needs.

- **Temperature:** error with standard deviation 1.0 + 1.0·h/48 °C at lead time h (1.1 °C at 6 h, 2.0 °C at 48 h), passed through Hargreaves.
- **Extra evaporation error:** a relative error of 8% + 4%·h/48. Temperature noise alone changes Hargreaves evapotranspiration by only about 4%, while real evapotranspiration forecasts in a Mediterranean climate have an RMSE of 0.70 mm/day one day ahead (Peddinti, California), about 12% of our summer evapotranspiration. The extra term stands for what Hargreaves does not see: clouds, wind and humidity.
- **Rain:** a real wet step is missed with probability 0.15 + 0.15·h/48; otherwise its amount gets a log-normal error. False alarms (probability 0.10 + 0.10·h/48, mean 2 mm) occur only within 48 h of real rain, because summer forecasts in Israel rarely invent rain out of nowhere. Forecast rain stays between 0 and 50 mm. The rain error sizes are our own assumption.
- **Structure:** errors along one forecast are correlated (ρ = 0.9 between consecutive steps); forecasts issued at different times are independent.
- **Level:** every error size is multiplied by a level L. L = 0 is a perfect forecast, L = 1 matches real 1–2 day forecasts (9% evaporation error at 6 h, 12% at 48 h), L = 2 is a poor forecast. Each run uses a fixed random seed.

Evapotranspiration forecast error by lead time (left) and the 5–95% band of the accumulated drier-than-planned error (right), for three levels:

![Forecast errors by lead time and level](../figures/forecast_errors.png)

### 4.3 CEMPC

At every step, with measured x and forecast v̂, CEMPC solves

$$\min_{u_0,\dots,u_{H-1}} \sum_{i=0}^{H-1} u_i^2 \quad \text{s.t.} \quad x_{i+1} = (1-c)\,x_i + u_i + \hat v_i,\; x_0 = x,\; x_{i+1} \ge x_{\min},\; 0 \le u_i \le u_{\max}$$

and applies only u₀ (receding horizon). It plans as if the forecast error w were zero, which is why the paper calls it certainty-equivalent. The QP is built once in cvxpy with the state and forecast as parameters and is solved with CLARABEL at every step, about 1 s per season. If a step had no solution the controller would water u_max; this never happened.

**Check:** with a perfect forecast CEMPC has zero violations and uses 1,456 mm in 2023, only 0.6% more than the best possible schedule (1,454 mm by a linear program that knows the whole season in advance).

### 4.4 Robust MPC: safety margin

Instead of the paper's learned uncertainty sets, we tighten the soil constraint by a margin that grows along the horizon:

$$x_{i} \ge x_{\min} + m_i, \qquad i = 1,\dots,H$$

If a plan is applied unchanged, the real state after i steps differs from the planned one by the accumulated forecast error

$$e_i = \sum_{j=0}^{i-1} (1-c)^{\,i-1-j}\, w_j$$

which does not depend on u. So m_i is read directly from forecasts: the 95th percentile of −e_i (drier than planned) over every 8-step forecast of May–Oct 2023, pooled over 10 forecast seeds. This is a constraint-tightening approximation of a 95% chance constraint, one step at a time. Test runs use different seeds, so the margin is never tested on its own forecasts.

At level 1: m = 0.21, 0.47, 0.78, 1.18, 1.56, 1.90, 2.24 and 2.69 mm for 6 to 48 h ahead. For Addition 1 the margin is recomputed at every forecast-error level.

## 5. Step 1 results: reproduction

On the test years the four controllers rank exactly as in the paper: CEMPC uses the least water but violates the limit on 35% of steps, the robust MPC is safe and uses 1.0% less water than the simple rule, and the weekly schedule uses the most. The gains are smaller than in Iowa.

### 5.1 Water and safety

Means of May–Oct 2024 and 2025, typical forecast (level 1); the MPC results are also averaged over 5 forecast seeds.

| Controller | Water [mm] | vs. simple rule | Steps below 30 mm | Worst deficit [mm] | Drainage loss [mm] | Paper: water (vs. rule) | Paper: below 30 mm |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Weekly schedule | 1,626 | +7.8% | 0% | 0 | 695 | 1,403 (+59%) | 0% |
| Simple rule | 1,508 | — | 0% | 0 | 591 | 882 | 0% |
| Robust MPC | 1,493 | −1.0% | 0.04% | 0.48 | 576 | 856 (−2.9%) | 0% |
| CEMPC | 1,470 | −2.5% | 35% | 1.54 | 555 | 840 (−4.7%) | 15% |
| Best possible (perfect knowledge) | 1,468 | −2.7% | 0% | 0 | — | — | — |

Water use (left) and share of steps below 30 mm (right), mean of the test years:

![Water use and safety per controller, test years](../figures/phase_c_overview.png)

### 5.2 Behaviour over the season

The soil-water traces show how each controller reaches its water use. The weekly schedule cannot react within a week, so it keeps the soil well above the limit and drifts upward in autumn as evaporation falls, losing more water to drainage. The simple rule zig-zags between about 31 and 33 mm. The robust MPC holds the soil about 1 mm above the limit. CEMPC holds it exactly at 30 mm, so every drier-than-forecast step ends below the limit, by up to 1.5 mm.

Soil water over the 2024 season (test year, typical forecast), one panel per controller:

![Soil water over the 2024 season for the four controllers](../figures/phase_c_soil_2024.png)

### 5.3 Comparison with the paper

1. **Ranking reproduced.** The order in water use (CEMPC < robust MPC < simple rule < weekly schedule) and in safety (only CEMPC violates) is the same as in the paper.
2. **Smaller savings.** The robust MPC saves 1.0% against the simple rule (paper 2.9%), and the weekly schedule is 8% worse than the rule (paper 59%). The difference is the climate: May–Oct in Bet Dagan has 14–33 mm of rain, so there is almost nothing to forecast and plan around, and a fixed schedule fits a steady dry summer well. In Iowa, rain makes both the schedule and the rule waste water that MPC can save.
3. **Near the limit of what control can do.** Even a controller that knows the whole season in advance saves only 2.7% against the simple rule. The robust MPC is within 25 mm (1.7%) of it, so in an Israeli summer the room for any controller is small.
4. **CEMPC fails more often than in Iowa** (35% vs. 15% of steps), but by small amounts. Without rain the plan sits on the limit almost all the time, so about every second drier-than-forecast step crosses it.
5. **The margin is conservative in closed loop.** It is designed for 95% per step, yet gives 0.04% violations, because the MPC re-plans every 6 h and corrects errors long before the full 48-h margin is needed. A smaller percentile could save a little more water; we keep 95% as agreed in the proposal.
6. **Total water is higher than in Iowa** (1,500 vs. 880 mm) because the Israeli season is hotter and almost rainless; all comparisons therefore use percentages.

## 6. Addition 1: forecast quality

*To be written after Phase D.* Plan: sweep the forecast error level from perfect (L = 0) to poor, several seeds per level, with the robust margin recomputed at each level; on May–Oct and on the whole year, where rain forecasts matter (Israeli winter rain is 390–620 mm per year). Output: water and violations against forecast error for all four controllers, and the error level at which MPC stops beating the simple rule.

## 7. Addition 2: day/night cost

*To be written after Phase E.* Plan: cost Σ R_k·u_k² with R_day > R_night. Because R changes within a day, the problem is made time-invariant by lifting: one lifted step = one day = 4 × 6 h (day, day, night, night), with the constraint x ≥ 30 at all four inner states. Check: with R_day = R_night the lifted MPC must match the normal MPC. Then sweep R_day/R_night and measure the night share of water, total water and violations.

## 8. Discussion and limitations

*Will be extended after the two additions.*

### 8.1 Cost Σu² versus the goal Σu

The paper minimizes Σu² while the real goal is total water Σu. The squared cost spreads water evenly over the horizon instead of concentrating it, and it makes the problem a strictly convex QP with a unique solution. In our runs the price is small: with a perfect forecast CEMPC (Σu²) uses only 0.6% more water than the best Σu schedule.

### 8.2 Limitations

- **Soil parameters from Iowa.** c = 0.025 and x_min = 30 mm come from the paper. As a rough check, FAO-56 gives a refill point of about 34 mm of plant-available water for cool-season grass with a 0.5 m root zone in sandy loam (assumed soil type, not measured at Bet Dagan), so 30 mm is plausible. Changing x_min would shift all controllers alike.
- **Simple soil model.** The linear model has no upper limit (field capacity) and no floor at x = 0. In May–Oct neither is reached by any controller; for whole-year runs the missing upper limit lets winter storms raise x to 100–138 mm.
- **Hargreaves evaporation.** It uses temperature only and gives almost the same rate by night as by day, which matters for Addition 2.
- **Synthetic forecasts.** Evaporation error sizes are matched to a published study, but the rain error sizes are our own assumption, and forecasts issued at different times have independent errors.
- **Guarantee per step.** The robust margin targets 95% per step, not a guarantee over the season; in closed loop the observed rate is far lower (0.04%).
- **One station, three years.** Results are for Bet Dagan 2023–2025 only.
- **Tuning rule.** Our tuning adds a neighbour condition to the paper's criterion; with the paper's exact criterion the classic controllers would show a few violations in the test years.

## 9. Conclusions

*To be written at the end.* So far: the paper's ranking of the four controllers holds on Israeli weather, but in a rainless summer the room for any controller is small (at most 2.7% against a well-tuned simple rule), and a simple safety margin is enough to make MPC safe at a cost of 1.6% water over CEMPC.

## References

1. C. Shang, W.-H. Chen, A. D. Stroock, F. You, "Robust Model Predictive Control of Irrigation Systems with Active Uncertainty Learning and Data Analytics," IEEE Transactions on Control Systems Technology; [arXiv:1810.05947](https://arxiv.org/abs/1810.05947).
2. G. H. Hargreaves, Z. A. Samani, "Reference crop evapotranspiration from temperature," Applied Engineering in Agriculture, 1985.
3. R. G. Allen, L. S. Pereira, D. Raes, M. Smith, [Crop evapotranspiration, FAO Irrigation and Drainage Paper 56](https://www.fao.org/4/X0490e/x0490e0e.htm), FAO, 1998.
4. S. R. Peddinti, ["Lead-time and cumulative-error evaluation of NBM-derived reference evapotranspiration forecasts using CIMIS records in California"](https://escholarship.org/uc/item/6sb9r80k), UC Davis.
5. Israel Meteorological Service, Bet Dagan station 10-minute data, 2023–2025.
6. S. Diamond, S. Boyd, "CVXPY: A Python-embedded modeling language for convex optimization," JMLR, 2016.
