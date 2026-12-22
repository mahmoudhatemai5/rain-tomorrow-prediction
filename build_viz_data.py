"""Precompute the Data explorer charts from the weatherAUS data.

The 14 MB CSV is never read by the app. Run this once after a clone:

    python build_viz_data.py

It reads ``wheather_clean.csv`` when present, otherwise the raw
``weatherAUS.csv`` (Kaggle "Rain in Australia"), reproduces the notebook's
cleaning steps, and writes ``artifacts/viz_data.json`` with exactly the
aggregates each figure needs: bar/line series, frequency counts, KDE curves,
box statistics, violin samples and the fixed 5,000-row scatter sample
(random_state=42, as in the notebook).
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).parent
OUT = ROOT / "artifacts" / "viz_data.json"

WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
SAMPLE_SIZE = 5000
VIOLIN_PER_CLASS = 4000
SEED = 42


def load_frame() -> tuple[pd.DataFrame, str]:
    """Read the widest available copy of the data and rebuild the notebook columns."""
    source = None
    for name in ("wheather_clean.csv", "weatherAUS.csv"):
        candidate = ROOT / name
        if candidate.exists():
            source = name
            break
    if source is None:
        raise SystemExit("Place wheather_clean.csv or weatherAUS.csv next to this script.")

    df = pd.read_csv(ROOT / source, na_values=["NA", ""])

    if "Date" in df.columns:
        dates = pd.to_datetime(df["Date"], errors="coerce")
        df["Year"] = dates.dt.year
        df["Month"] = dates.dt.month
        df["Day_Name"] = dates.dt.day_name()

    if df["RainTomorrow"].dtype == object:
        df["RainTomorrow"] = df["RainTomorrow"].map({"Yes": 1, "No": 0})
    df = df[df["RainTomorrow"].notna()].copy()
    df["RainTomorrow"] = df["RainTomorrow"].astype(int)

    df["AvgTemp"] = (df["MinTemp"] + df["MaxTemp"]) / 2
    df["AvgCloud"] = (df["Cloud9am"] + df["Cloud3pm"]) / 2
    df["AvgHumidity"] = (df["Humidity9am"] + df["Humidity3pm"]) / 2
    return df, source


def kde(values: np.ndarray, points: int = 220) -> dict:
    """Gaussian kernel density on an even grid (Silverman's rule), no SciPy needed."""
    values = np.asarray(values, dtype=float)
    values = values[np.isfinite(values)]
    n = values.size
    sd = float(values.std(ddof=1))
    iqr = float(np.subtract(*np.percentile(values, [75, 25])))
    spread = min(sd, iqr / 1.349) if iqr > 0 else sd
    if n < 2 or spread <= 0:
        return {"x": [], "y": []}
    bandwidth = 0.9 * spread * n ** (-0.2)
    grid = np.linspace(values.min(), values.max(), points)
    # Chunked so a 145k-row column never builds one huge matrix.
    density = np.zeros_like(grid)
    step = 20000
    for start in range(0, n, step):
        chunk = values[start:start + step][:, None]
        density += np.exp(-0.5 * ((grid[None, :] - chunk) / bandwidth) ** 2).sum(axis=0)
    density /= n * bandwidth * np.sqrt(2 * np.pi)
    return {"x": [round(float(v), 3) for v in grid], "y": [round(float(v), 6) for v in density]}


def station_means(df: pd.DataFrame, column: str, top: int, ascending: bool) -> list[dict]:
    means = df.groupby("Location")[column].mean().dropna()
    means = means.sort_values(ascending=ascending).head(top)
    return [{"location": name, "value": round(float(value), 3)} for name, value in means.items()]


def binned_mean(df: pd.DataFrame, x: str, y: str, step: float, min_count: int = 30) -> dict:
    """Mean of ``y`` for each bin of ``x`` (the notebook's line plot, without the noise)."""
    binned = df[[x, y]].dropna()
    bins = (binned[x] / step).round() * step
    grouped = binned.groupby(bins)[y].agg(["mean", "count"])
    grouped = grouped[grouped["count"] >= min_count]
    return {
        "x": [round(float(v), 3) for v in grouped.index],
        "y": [round(float(v), 4) for v in grouped["mean"]],
        "count": [int(v) for v in grouped["count"]],
    }


def box_stats(values: pd.Series) -> dict:
    clean = values.dropna().to_numpy(dtype=float)
    q1, median, q3 = (float(v) for v in np.percentile(clean, [25, 50, 75]))
    iqr = q3 - q1
    low_fence, high_fence = q1 - 1.5 * iqr, q3 + 1.5 * iqr
    inside = clean[(clean >= low_fence) & (clean <= high_fence)]
    return {
        "q1": round(q1, 3),
        "median": round(median, 3),
        "q3": round(q3, 3),
        "low": round(float(inside.min()), 3),
        "high": round(float(inside.max()), 3),
        "mean": round(float(clean.mean()), 3),
        "sd": round(float(clean.std(ddof=1)), 3),
        "outliers_low": int((clean < low_fence).sum()),
        "outliers_high": int((clean > high_fence).sum()),
    }


def build() -> dict:
    df, source = load_frame()
    dates = pd.to_datetime(df["Date"], errors="coerce") if "Date" in df.columns else None
    sample = df.sample(SAMPLE_SIZE, random_state=SEED)
    # seaborn drops missing rows silently; do the same so Plotly never sees a NaN.
    scatter_th = sample[["AvgTemp", "AvgHumidity", "RainTomorrow"]].dropna()
    scatter_tr = sample[["AvgTemp", "Rainfall"]].dropna()

    rain_rate = df.groupby("Location")["RainTomorrow"].mean().mul(100).sort_values(ascending=False)

    monthly = df.groupby("Month")["Rainfall"].mean()
    weekday = df.groupby("Day_Name", observed=True)["Rainfall"].mean().reindex(WEEKDAYS)

    temp_freq = df["MaxTemp"].value_counts().sort_index()

    # Temperature vs rainfall: the notebook's regplot line, fitted on the same sample.
    fit_x = scatter_tr["AvgTemp"].to_numpy(dtype=float)
    fit_y = scatter_tr["Rainfall"].to_numpy(dtype=float)
    slope, intercept = np.polyfit(fit_x, fit_y, 1)
    correlation = float(np.corrcoef(fit_x, fit_y)[0, 1])
    x0, x1 = float(fit_x.min()), float(fit_x.max())

    violin = {}
    for label in (0, 1):
        series = df.loc[df["RainTomorrow"] == label, "AvgHumidity"].dropna()
        drawn = series.sample(min(VIOLIN_PER_CLASS, series.size), random_state=SEED)
        violin[str(label)] = {
            "sample": [round(float(v), 2) for v in drawn],
            "mean": round(float(series.mean()), 3),
            "median": round(float(series.median()), 3),
            "count": int(series.size),
        }

    return {
        "source": source,
        "rows": int(df.shape[0]),
        "locations": int(df["Location"].nunique()),
        "date_min": dates.min().strftime("%d %b %Y") if dates is not None else "",
        "date_max": dates.max().strftime("%d %b %Y") if dates is not None else "",
        "rain_rate": round(float(df["RainTomorrow"].mean()), 4),
        "station_max_temp": station_means(df, "MaxTemp", 10, ascending=False),
        "station_min_temp": station_means(df, "MinTemp", 10, ascending=True),
        "station_sunshine": station_means(df, "Sunshine", 10, ascending=False),
        "station_humidity": station_means(df, "AvgHumidity", 10, ascending=False),
        "station_rain_rate": [
            {"location": name, "rate": round(float(value), 2)} for name, value in rain_rate.head(15).items()
        ],
        "yearly_temp": [
            {"year": int(year), "value": round(float(value), 3)}
            for year, value in df.groupby("Year")["AvgTemp"].mean().dropna().items()
        ],
        "yearly_cloud": [
            {"year": int(year), "value": round(float(value), 3)}
            for year, value in df.groupby("Year")["AvgCloud"].mean().dropna().items()
        ],
        "yearly_humidity": [
            {"year": int(year), "value": round(float(value), 3)}
            for year, value in df.groupby("Year")["AvgHumidity"].mean().dropna().items()
        ],
        "max_temp_freq": {
            "temp": [round(float(v), 2) for v in temp_freq.index],
            "count": [int(v) for v in temp_freq.values],
        },
        "evap_vs_humidity": binned_mean(df, "AvgHumidity", "Evaporation", step=2),
        "evap_vs_sunshine": binned_mean(df, "Sunshine", "Evaporation", step=0.5, min_count=50),
        "rain_counts": {
            "labels": ["No rain", "Rain"],
            "counts": [int((df["RainTomorrow"] == 0).sum()), int((df["RainTomorrow"] == 1).sum())],
        },
        "rainfall_month": [
            {"month": int(month), "value": round(float(value), 4)}
            for month, value in monthly.dropna().items()
        ],
        "rainfall_weekday": [
            {"day": day, "value": round(float(value), 4)}
            for day, value in weekday.dropna().items()
        ],
        "humidity_kde": kde(df["AvgHumidity"]),
        "temp_box": box_stats(df["AvgTemp"]),
        "humidity_violin": violin,
        "scatter_temp_humidity": {
            "temp": [round(float(v), 2) for v in scatter_th["AvgTemp"]],
            "humidity": [round(float(v), 2) for v in scatter_th["AvgHumidity"]],
            "rain": [int(v) for v in scatter_th["RainTomorrow"]],
        },
        "scatter_temp_rainfall": {
            "temp": [round(float(v), 2) for v in scatter_tr["AvgTemp"]],
            "rainfall": [round(float(v), 2) for v in scatter_tr["Rainfall"]],
            "line": {
                "slope": round(float(slope), 5),
                "intercept": round(float(intercept), 4),
                "x0": round(x0, 2),
                "x1": round(x1, 2),
                "y0": round(slope * x0 + intercept, 4),
                "y1": round(slope * x1 + intercept, 4),
                "r": round(correlation, 4),
            },
        },
    }


if __name__ == "__main__":
    payload = build()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, separators=(",", ":")))
    print(f"wrote {OUT} ({OUT.stat().st_size / 1024:.0f} KB) from {payload['source']}")
