"""Load the preprocessed 6-hour weather and cut it into seasons."""
import pandas as pd
from config import DATA, SEASONS, DEFAULT_SEASON


def load_weather_6h():
    w = pd.read_csv(DATA / "weather_6h.csv", parse_dates=["time_local"], index_col="time_local")
    return w


def season(year, name=DEFAULT_SEASON, weather=None):
    """Weather rows of one season. Columns used later: rain [mm], ET [mm], net = rain - ET, T [°C]."""
    w = load_weather_6h() if weather is None else weather
    start, end = SEASONS[name]
    s = w.loc[f"{year}-{start} 00:00":f"{year}-{end} 18:00"].copy()
    assert len(s) > 0, f"no data for {year} {name}"
    return s
