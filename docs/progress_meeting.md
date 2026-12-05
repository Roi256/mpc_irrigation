# Progress Meeting – MPC in Irrigation Systems

> Snapshot of the live doc (https://claude.ai/artifact/WwJaCp7pNmHCQEGzXT5Qfn), 5 Dec 2026. Meeting: 23 Dec 2026.

Roi Yanai, Maya Ran Bashusha. Step 1 (reproduction of Shang et al. on Israeli weather) is complete. In the Israeli rainy season, whose rain is close to the paper's season, the weekly schedule (+50% water vs. the simple rule) and CEMPC (−3.7%) behave as in the paper; our simple robust MPC is safe but uses 3.2% more water than the rule.

## Setup

We use the paper's model and constraints unchanged and run them on Bet Dagan weather 2022–2025, in three seasons: the whole year (main result), the rainy season Nov–Apr (comparison with the paper) and May–Oct (short extra). Each is tuned on its 2023 season and tested on 2024 and 2025.

- **Model (paper):** x(k+1) = (1−c)·x(k) + u(k) + v(k) + w(k), Δt = 6 h, c = 0.025, x ≥ 30 mm, 0 ≤ u ≤ 10 mm, horizon 8 steps (48 h), cost Σu².
- **Why the rainy season:** the paper's Iowa season (May–Oct) gets about 620 mm of rain; the Israeli rainy season gets 320–565 mm, the Israeli May–Oct only 14–33 mm.
- **Weather:** IMS Bet Dagan, 10-min data, summed to 6-h steps; evaporation by Hargreaves as in the paper.
- **Forecasts:** synthetic = real weather + error growing with lead time; level 1 matches real 1–2 day evaporation forecasts (≈ 12% error); rain is missed, misjudged or falsely forecast.
- **Controllers:**
  - **Weekly schedule** and **simple rule**, re-tuned for each season with the paper's criterion (plus: neighbouring settings must also be safe).
  - **CEMPC:** the paper's MPC, trusts the forecast.
  - **Robust MPC:** x ≥ 30 + m_k with a rain-aware margin: large (2.3 to 9.2 mm) when the forecast shows rain within 48 h, small (0.2 to 1.3 mm) otherwise; 95th percentile of the 2023 forecast errors.
- **Initial soil water:** from a 30-day warm-up before each season.

## Results (test seasons 2024 and 2025)

Water relative to the simple rule and share of steps below 30 mm; typical forecast (level 1), MPCs averaged over 5 forecast seeds.

| Controller | Rainy season: water vs. rule | Below 30 mm | Paper (Iowa): vs. rule | Paper: below 30 mm | Whole year: vs. rule | May–Oct: vs. rule |
| --- | --- | --- | --- | --- | --- | --- |
| Weekly schedule | +49.7% | 0% | +59% | 0% | +27.6% | +7.8% |
| Simple rule | 775 mm | 0.21% | 882 mm | 0% | 2,291 mm | 1,508 mm |
| Robust MPC | +3.2% | 0.21% | −2.9% | 0% | −0.4% | −1.5% |
| CEMPC | −3.7% | 19% | −4.7% | 15% | −3.5% | −2.5% |
| Best possible (perfect knowledge) | −4.6% | 0% | — | — | −3.8% | −2.7% |

Water use (left) and safety (right) per controller, rainy season:

![Water use and safety per controller, rainy season](../figures/phase_c_overview_wet.png)

## Findings

1. **The rainy season reproduces the paper's schedule and CEMPC.** The weekly schedule uses 50% more water than the rule (paper 59%); CEMPC saves 3.7% (paper 4.7%) with 19% of steps below the limit (paper 15%).
2. **A good simple rule is hard to beat.** Perfect knowledge saves only 4.6% against it in the rainy season and 3.8% over the whole year, because the rule stops by itself after rain.
3. **A simple 95% margin is too cautious when rain is forecast.** It keeps the soil higher in case the rain does not come; in the rainy season the robust MPC uses 3.2% more water than the rule, where the paper's data-driven version saved 2.9%.
4. **The margin is conservative in closed loop.** Designed for 95% per step, it gives only 0.2% violations. At the 80th percentile the robust MPC saves 2.0% in the rainy season with 2.5% violations.
5. **Without rain there is little to gain.** In May–Oct all differences are below 3%.

## Updates and questions for the professor

1. **Update:** the robust MPC now uses a rain-aware margin instead of the single fixed margin in the proposal. The fixed margin applied the large rain margin also on dry days; it is kept in the report as a comparison (it uses 0.8–5.4% more water than the rain-aware one).
2. **Update:** the comparison with the paper is made on the Israeli rainy season (Nov–Apr), whose rain matches the paper's season; the whole year is the main result and May–Oct a short extra. 2022 data was added for this.
3. What is the deadline and the expected format of the final report?
4. May we report the margin percentile as a tuning parameter (e.g. 80% instead of 95%), since the closed-loop violations stay far below 5%?
5. The paper's model has no upper limit on soil water (winter peaks reach 100–165 mm). May we add a simple field-capacity cap?
6. Is a synthetic forecast with an extra evaporation-error term acceptable in place of archived forecasts?

## Next steps

- **Addition 1, forecast quality (late Dec – early Jan):** sweep the forecast error level from perfect to poor, several seeds per level, with the margins recomputed at each level; whole year, rainy season and briefly May–Oct. Output: water and violations vs. forecast error, and the error level where MPC stops beating the simple rule.
- **Addition 2, day/night cost (January):** cost Σ R_k·u_k² with R_day > R_night, lifted model with one step = one day (4 × 6 h). Check: with R_day = R_night it matches the normal MPC. Then sweep R_day/R_night and measure the night share of water and the extra water used.
- **Report:** sections on the paper, model, methods and Step 1 results are drafted; results sections follow each addition.
