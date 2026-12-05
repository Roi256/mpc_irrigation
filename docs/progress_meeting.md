# Progress Meeting – MPC in Irrigation Systems

> Snapshot of the live doc (https://claude.ai/artifact/WwJaCp7pNmHCQEGzXT5Qfn), 5 Dec 2026. Meeting: 23 Dec 2026.

Roi Yanai, Maya Ran Bashusha. Step 1 (reproduction of Shang et al. on Israeli weather) is complete. Over the whole year, including the rainy season, the paper's ranking holds only with a rain-aware safety margin; with the approved fixed margin the robust MPC uses 1.1% more water than the simple rule.

## Setup

We use the paper's model and constraints unchanged and run them on Bet Dagan weather. The main season is the whole year, because 95% of Israel's rain falls in Nov–Apr; May–Oct, the paper's months, is a secondary comparison. Tuning uses 2023, testing 2024–2025.

- **Model (paper):** x(k+1) = (1−c)·x(k) + u(k) + v(k) + w(k), Δt = 6 h, c = 0.025, x ≥ 30 mm, 0 ≤ u ≤ 10 mm, horizon 8 steps (48 h), cost Σu².
- **Weather:** IMS Bet Dagan, 10-min data 2023–2025, summed to 6-h steps; evaporation by Hargreaves as in the paper. Rain 390–620 mm per year, but only 14–33 mm in May–Oct.
- **Forecasts:** synthetic = real weather + error growing with lead time; level 1 matches real 1–2 day evaporation forecasts (≈ 12% error); rain is missed, overestimated or falsely forecast.
- **Controllers:**
    - **Weekly schedule:** u = max(b − a·x, 0) fixed for a week; tuned on the whole year 2023: a = 0.025, b = 3.3 mm.
    - **Simple rule:** water C when x ≤ δ; tuned δ = 32.75 mm, C = 2.5 mm.
    - **CEMPC:** the paper's MPC, trusts the forecast.
    - **Robust MPC, fixed margin (approved):** x ≥ 30 + m_k, m_k = 95th percentile of the 2023 drier-than-planned forecast error (0.2 mm one step ahead to 4.5 mm at 48 h).
    - **Robust MPC, rain-aware (our extension):** a large margin (2.5 to 8.9 mm) when the forecast shows rain within 48 h, a small one (0.2 to 1.3 mm) otherwise.
- **Tuning:** the paper's criterion (least water with zero violations on 2023), plus the condition that neighbouring settings are also safe.
- **Initial soil water:** 40 mm on 2 January (whole year); April warm-up for May–Oct.

## Results (test years 2024–2025)

Over the whole year CEMPC uses 3.2% less water than the simple rule but ends 27% of steps below 30 mm; the rain-aware robust MPC is safe and uses 0.25% less; the approved fixed-margin robust MPC is safe but uses 1.1% more. Means of 2024 and 2025, typical forecast (level 1), MPCs also over 5 forecast seeds.

| Controller | Whole year: water [mm] | vs. rule | Below 30 mm | May–Oct: vs. rule | Paper: vs. rule | Paper: below 30 mm |
| --- | --- | --- | --- | --- | --- | --- |
| Weekly schedule | 2,936 | +27.8% | 0% | +7.8% | +59% | 0% |
| Simple rule | 2,298 | — | 0% | — | — | 0% |
| Robust MPC, fixed margin | 2,324 | +1.1% | 0.02% | −1.0% | −2.9% | 0% |
| Robust MPC, rain-aware | 2,292 | −0.25% | 0.15% | −1.5% | — | — |
| CEMPC | 2,224 | −3.2% | 27% | −2.5% | −4.7% | 15% |
| Best possible (perfect knowledge) | 2,216 | −3.5% | 0% | −2.7% | — | — |

Water use (left) and safety (right) per controller, whole year:

![Water use and safety per controller, whole year, mean of 2024–2025](../figures/phase_c_overview_year.png)

## Findings

1. **Rain makes the fixed schedule expensive.** The weekly schedule uses 28% more water than the rule over the whole year, but only 8% more in the dry May–Oct (paper 59%).
2. **A good simple rule is hard to beat, even with rain.** Perfect knowledge of the whole year saves only 3.5% against it (2.7% in May–Oct), because the rule stops by itself after rain; MPC can only skip the last waterings before rain.
3. **The fixed margin is too costly over the whole year.** Rain-forecast errors make it large (4.5 mm at 48 h) on every step, also on dry days, costing 100 mm per year over CEMPC: more than the whole possible saving.
4. **A rain-aware margin fixes it.** Large only when the forecast shows rain, it restores the paper's ranking with 0.15% violations, the same idea as the paper's forecast-dependent rain uncertainty set.
5. **CEMPC fails more often than in the paper** (27% vs. 15%), by at most 2.1 mm, because it holds x exactly at 30 mm.

## Questions for the professor

1. What is the deadline and the expected format of the final report?
2. We made the whole year the main season (the paper used May–Oct) because Israeli rain falls in winter. Is that acceptable, with May–Oct kept as a direct comparison?
3. Over the whole year the approved fixed-margin robust MPC loses to the simple rule. Is it acceptable to report our rain-aware margin next to it as an extension?
4. The paper's model has no upper limit on soil water (winter peaks reach 100–165 mm). May we add a simple field-capacity cap?
5. Is the extra tuning condition (neighbouring settings must also be safe) acceptable, or should we use exactly the paper's criterion?
6. Is a synthetic forecast with an extra evaporation-error term acceptable in place of archived forecasts?

## Next steps

- **Addition 1, forecast quality (late Dec – early Jan):** sweep the forecast error level from perfect to poor, several seeds per level, with both margins recomputed at each level; whole year first, May–Oct second. Output: water and violations vs. forecast error, and the error level where MPC stops beating the simple rule.
- **Addition 2, day/night cost (January):** cost Σ R_k·u_k² with R_day > R_night, lifted model with one step = one day (4 × 6 h). Check: with R_day = R_night it matches the normal MPC. Then sweep R_day/R_night and measure the night share of water and the extra water used.
- **Report:** sections on the paper, model, methods and Step 1 results are drafted; results sections follow each addition.
