# MPC in Irrigation Systems — Linear MPC course project (TAU)

Roi Yanai · Maya Ran Bashusha

Reproduction of Shang et al., "Robust MPC of Irrigation Systems with Active Uncertainty Learning
and Data Analytics" (IEEE Trans.), on Bet Dagan weather 2022–2025, plus two additions:
1. Forecast quality sweep (change to the disturbance v, w)
2. Day/night cost weighting with a 4-step lifted model (change to the cost)

Every modelling choice is recorded in the **Decision Log** (IDs D-01, D-02, ... appear in code comments).

* `docs/report.md` — snapshot of the project report (live doc: https://claude.ai/artifact/EQPdoAdN9XZBYm2H2uEvvv)
* `docs/decision_log.md` — snapshot of the decision log (live doc: https://claude.ai/artifact/XK59vKPfnNfW9LPgTBsZ3e)
* `docs/progress_meeting.md` — one-page summary for the progress meeting (live doc: https://claude.ai/artifact/WwJaCp7pNmHCQEGzXT5Qfn)
* `docs/report_he.md`, `docs/decision_log_he.md`, `docs/progress_meeting_he.md` — Hebrew versions (the English files are the reference)

The live docs are the master copies; the snapshots are refreshed when sections are finished.

## Setup
```bash
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python src/preprocess.py        # data_raw/*.csv -> data/weather_6h.csv, weather_12h.csv, figures
python -m pytest -q tests       # simulator checks
python run_phase_a.py           # baseline check run -> results/phase_a_metrics.csv
```

## Layout
| Path | What |
| --- | --- |
| `data_raw/` | IMS 10-min CSVs, Bet Dagan, one per year 2022–2025 (do not edit) |
| `data/` | preprocessed 6 h / 12 h weather + quality report |
| `src/config.py` | all parameters (model, limits, season, split, x0) |
| `src/preprocess.py` | cleaning, local time, Hargreaves ET |
| `src/data.py` | load weather, cut a season |
| `src/forecast.py` | forecast providers (`window(k, H)`); perfect now, noisy in Phase B |
| `src/simulator.py` | closed-loop simulation + metrics |
| `src/controllers/` | controllers (`reset()`, `act(k, x, time, v_hat)`) |
| `tests/` | checks |
| `results/`, `figures/` | outputs |

## Interfaces (agree before splitting Phase B)
* **Controller:** `reset()`; `act(k, x, time, v_hat) -> u` where `v_hat` is the length-H forecast of net water (rain − ET) made at step k.
* **Forecast provider:** `window(k, H) -> np.array(H)`.
* **Simulator:** `simulate(ctrl, weather, forecaster, x0) -> DataFrame[x, u, d, x_next]`; `metrics(traj) -> dict`.
  The simulator clips u to [0, u_max] and always applies the *real* weather.

## Workflow
* `main` branch must always run. Work on a branch per task (`baselines`, `forecast`, `cempc`, ...), merge when tests pass.
* Any new choice → add a row to the Decision Log before merging.

## Seasons
Three seasons (D-11), each labelled by the year it ends in; tuning on 2023, testing on 2024–2025:
* `year` – the whole year (**main result**)
* `wet` – the Israeli rainy season, 1 Nov – 30 Apr (comparison with the paper, whose rainy May–Oct season has similar rain)
* `dry` – May–Oct, the paper's months (short extra comparison)

Every run script takes the season as its argument (default `year`); outputs end in `_year` / `_wet` / `_dry`.

## Phase B
```bash
python run_tune_baselines.py year   # step 4: grid-search the weekly schedule and simple rule on 2023
python run_forecast_check.py year   # step 5: size of the synthetic forecast errors by lead time and level
python run_cempc_check.py       # step 6: CEMPC with perfect / typical forecasts, 2023-2025
python run_rmpc_check.py year       # step 7: margin m_k from 2023, robust MPC vs CEMPC on 2024-2025
```

## Phase C (reproduction results)
```bash
python run_phase_c.py year          # all controllers, 2023-2025, tables + figures
python run_phase_c.py wet           # rainy season (comparison with the paper)
python run_phase_c.py dry           # May-Oct
python run_margin_percentile.py wet # robust margin at the 95th/90th/80th percentile
```
`results/phase_c_summary_{year,dry}.csv` (test-year means vs the paper) and `results/phase_c_monthly_{year,dry}.csv` are kept in Git.
Controllers in Phase C: weekly schedule, simple rule, robust MPC (rain-aware margin, D-32), CEMPC. `RobustMPC(margin)` (fixed margin, the proposal's version, D-06) stays in the code but is no longer run.

Forecasts: `NoisyForecast(weather, level, seed)` (src/forecast.py). level 0 = perfect, 1 = typical real
1–2 day forecast, 2 = poor. Error sizes are in `NOISE` (Decision Log D-23). `f.w` holds the forecast
errors w = net_true − v_hat for every step and lead (used for the robust margin m(k)).
MPC: `src/controllers/mpc.py` — `CEMPC()`, `RainAwareRobustMPC(m_rain, m_dry)` and the older `RobustMPC(margin)` (cvxpy, CLARABEL, D-25).
Robust margin: `src/margin.py` — `compute_margin_rain_aware(weather, level)` and `compute_margin(weather, level)` (95th percentile, calibration seeds 0–9; test runs use seeds 100+).
