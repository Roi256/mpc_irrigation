"""
Step 1 - weather preprocessing for the irrigation MPC project.

Input : IMS 10-minute observations, Bet Dagan, 2023-2025 (data_raw/bet_dagan_YYYY.csv)
Output: data/weather_6h.csv   - 6-hour steps (paper's sampling time)
        data/weather_12h.csv  - 12-hour day/night steps (Addition 2, lifted model)
        data/quality_report.txt
        figures/*.png

Choices (state them in the report):
  * Time zone: the raw data is UTC. We work in Israel standard time (UTC+2, fixed, no DST)
    so that 6-hour blocks are 00-06, 06-12, 12-18, 18-24 local and "day" = 06:00-18:00.
  * Gaps: temperature/humidity/wind gaps are linearly interpolated in time; missing rain
    readings are set to 0 (all gaps are short; the longest is 8.5 h on a summer night).
  * Evapotranspiration: Hargreaves formula exactly as in the paper (eq. 46),
        e_hat = Gamma_c * RA * sqrt(TD) * (T + 17.8)       [mm/day]
    with Gamma_c = 0.0023, RA from FAO-56 for the station latitude, TD = annual mean of the
    daily temperature range, T = mean temperature of the step. The daily rate is converted
    to a 6-hour amount by dividing by 4 (12-hour: by 2).
"""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent.parent   # project root (this file is in src/)
RAW = ROOT / "data_raw"
OUT = ROOT / "data"
FIG = ROOT / "figures"

LAT_DEG = 32.0072      # Bet Dagan station latitude
GAMMA_C = 0.0023       # Hargreaves crop parameter (paper, Sec. VI-A)
LOCAL_OFFSET = pd.Timedelta(hours=2)   # Israel standard time, fixed

COLS = {
    "Date & Time (UTC)": "time_utc",
    "Temperature (°C)": "T",
    "Maximum temperature (°C)": "Tmax",
    "Minimum temperature (°C)": "Tmin",
    "Relative humidity (%)": "RH",
    "Wind speed (m/s)": "wind",
    "Rainfall (mm)": "rain",
}


def load_raw():
    frames = []
    for f in sorted(RAW.glob("bet_dagan_*.csv")):
        df = pd.read_csv(f, encoding="utf-8-sig")
        df = df.rename(columns=COLS)[list(COLS.values())]
        frames.append(df)
    df = pd.concat(frames, ignore_index=True)
    df["time_utc"] = pd.to_datetime(df["time_utc"], dayfirst=True)
    for c in ["T", "Tmax", "Tmin", "RH", "wind", "rain"]:
        df[c] = pd.to_numeric(df[c], errors="coerce")       # '-' -> NaN
    df = df.drop_duplicates("time_utc").sort_values("time_utc").set_index("time_utc")
    return df


def clean(df, report):
    full = pd.date_range(df.index.min(), df.index.max(), freq="10min")
    n_missing = len(full.difference(df.index))
    report.append(f"10-min records: {len(df)}, missing time steps: {n_missing} "
                  f"({100 * n_missing / len(full):.3f}%)")
    for c in ["T", "Tmax", "Tmin", "RH", "wind", "rain"]:
        report.append(f"  bad readings ('-') in {c}: {int(df[c].isna().sum())}")
    df = df.reindex(full)
    # gap lengths, for the report
    miss = df["T"].isna()
    runs = miss.ne(miss.shift()).cumsum()[miss]
    longest = runs.value_counts().max() if len(runs) else 0
    report.append(f"Longest temperature gap: {longest} steps ({longest * 10 / 60:.1f} h)")
    # gaps longer than 6 h (one in Jul 2024, ~27 h) are filled with the same time of the
    # previous day, to keep the daily temperature cycle; short gaps are interpolated.
    long_gap = miss.groupby(miss.ne(miss.shift()).cumsum()).transform("sum") > 36
    for c in ["T", "Tmax", "Tmin", "RH", "wind"]:
        df[c] = df[c].where(~(long_gap & df[c].isna()), df[c].shift(144))
        df[c] = df[c].interpolate(method="time", limit_direction="both")
    df["rain"] = df["rain"].fillna(0.0)
    # sanity checks
    assert (df["rain"] >= 0).all()
    assert df["T"].between(-10, 50).all()
    df.index.name = "time_utc"
    return df


def extraterrestrial_radiation_mm(doy, lat_deg=LAT_DEG):
    """FAO-56 eqs. 21-25. Returns RA in mm/day of evaporation (0.408 * MJ/m2/day)."""
    phi = np.deg2rad(lat_deg)
    dr = 1 + 0.033 * np.cos(2 * np.pi / 365 * doy)
    delta = 0.409 * np.sin(2 * np.pi / 365 * doy - 1.39)
    ws = np.arccos(-np.tan(phi) * np.tan(delta))
    gsc = 0.0820
    ra_mj = 24 * 60 / np.pi * gsc * dr * (ws * np.sin(phi) * np.sin(delta)
                                          + np.cos(phi) * np.cos(delta) * np.sin(ws))
    return 0.408 * ra_mj


def daily_temperature_range(df_local):
    daily = df_local.resample("1D").agg({"Tmax": "max", "Tmin": "min"})
    daily["range"] = daily["Tmax"] - daily["Tmin"]
    td_year = daily["range"].groupby(daily.index.year).mean()   # annual mean (paper's TD)
    return td_year


def aggregate(df_local, hours, td_year):
    offset = "6h" if hours == 12 else "0h"          # 12-h steps: 06-18 day, 18-06 night
    agg = df_local.resample(f"{hours}h", offset=offset).agg({"T": "mean", "rain": "sum", "RH": "mean", "wind": "mean"})
    doy = agg.index.dayofyear.values
    agg["RA_mm_day"] = extraterrestrial_radiation_mm(doy)
    agg["TD"] = agg.index.year.map(td_year).values
    et_day = GAMMA_C * agg["RA_mm_day"] * np.sqrt(agg["TD"]) * (agg["T"] + 17.8)   # mm/day
    agg["ET"] = (et_day * hours / 24).clip(lower=0)                                  # mm per step
    agg["net"] = agg["rain"] - agg["ET"]          # p - e : real weather term (v + w)
    agg.index.name = "time_local"
    return agg


def main():
    OUT.mkdir(exist_ok=True)
    FIG.mkdir(exist_ok=True)
    report = ["Bet Dagan weather preprocessing report", "=" * 40]

    df = clean(load_raw(), report)
    df_local = df.copy()
    df_local.index = df_local.index + LOCAL_OFFSET
    # keep whole local days only (first day starts 02:00 local, last day may be partial)
    start = df_local.index.min().ceil("1D")
    end = df_local.index.max().floor("1D")
    df_local = df_local[(df_local.index >= start) & (df_local.index < end)]
    report.append(f"Period used (local time UTC+2): {start.date()} to {(end - pd.Timedelta('1D')).date()}")

    td_year = daily_temperature_range(df_local)
    report.append("Annual mean daily temperature range TD [°C]: "
                  + ", ".join(f"{y}: {v:.2f}" for y, v in td_year.items()))

    w6 = aggregate(df_local, 6, td_year)
    w12 = aggregate(df_local, 12, td_year)
    # drop the partial first/last 12-h blocks created by the 06:00 offset
    w12 = w12[(w12.index >= start + pd.Timedelta("6h")) & (w12.index + pd.Timedelta("12h") <= end)]
    w12["period"] = np.where(w12.index.hour == 6, "day", "night")   # 06-18 day, 18-06 night
    w6.to_csv(OUT / "weather_6h.csv", float_format="%.4f")
    w12.to_csv(OUT / "weather_12h.csv", float_format="%.4f")

    # yearly / monthly summaries for the report
    yearly = w6.groupby(w6.index.year)[["rain", "ET"]].sum()
    report.append("\nYearly totals [mm]:\n" + yearly.round(1).to_string())
    monthly = w6.groupby([w6.index.year, w6.index.month])[["rain", "ET"]].sum().round(1)
    report.append("\nMonthly totals [mm]:\n" + monthly.to_string())
    et_daily = w6["ET"].resample("1D").sum()
    et_daily_summer = et_daily[et_daily.index.month.isin([6, 7, 8])]
    report.append(f"\nSummer (Jun-Aug) mean ET: {et_daily_summer.mean():.2f} mm/day "
                  f"(typical reference ET for central Israel: ~5-6 mm/day)")
    (OUT / "quality_report.txt").write_text("\n".join(report), encoding="utf-8")
    print("\n".join(report[:12]))
    print(yearly.round(1))
    print(f"Summer mean ET {et_daily_summer.mean():.2f} mm/day")

    # ---- figures
    m = w6.resample("MS")[["rain", "ET"]].sum()
    fig, ax = plt.subplots(figsize=(11, 4))
    x = np.arange(len(m))
    ax.bar(x - 0.2, m["rain"], 0.4, label="Rain", color="#2b6cb0")
    ax.bar(x + 0.2, m["ET"], 0.4, label="Evapotranspiration (Hargreaves)", color="#dd6b20")
    ax.set_xticks(x[::3])
    ax.set_xticklabels([d.strftime("%b %Y") for d in m.index[::3]], rotation=0)
    ax.set_ylabel("mm per month")
    ax.set_title("Bet Dagan: monthly rain vs. evapotranspiration, 2023–2025")
    ax.legend(frameon=False)
    for s in ["top", "right"]:
        ax.spines[s].set_visible(False)
    fig.tight_layout()
    fig.savefig(FIG / "monthly_rain_et.png", dpi=150)

    fig, axes = plt.subplots(2, 1, figsize=(11, 5), sharex=True)
    wk = w6.loc["2024-01-10":"2024-01-24"]
    axes[0].bar(wk.index, wk["rain"], width=0.22, color="#2b6cb0")
    axes[0].set_ylabel("Rain [mm / 6 h]")
    axes[0].set_title("Two winter weeks (Jan 2024), 6-hour steps")
    axes[1].plot(wk.index, wk["ET"], color="#dd6b20")
    axes[1].set_ylabel("ET [mm / 6 h]")
    for a in axes:
        for s in ["top", "right"]:
            a.spines[s].set_visible(False)
    fig.tight_layout()
    fig.savefig(FIG / "winter_sample.png", dpi=150)


if __name__ == "__main__":
    main()
