"""Data explorer — the notebook's visualisations, drawn from artifacts/viz_data.json.

Every figure here reads a precomputed aggregate (build_viz_data.py), so the app
never touches the 14 MB CSV at runtime. Plotly only, styled with theme.PLOTLY_*.
"""

from __future__ import annotations

import json
from pathlib import Path

import plotly.graph_objects as go

import theme

ART = Path(__file__).parent / "artifacts"

RAIN_COLOR = theme.WARM
DRY_COLOR = theme.ACCENT


def load(path: Path | str | None = None) -> dict:
    target = Path(path) if path else ART / "viz_data.json"
    return json.loads(target.read_text())


def _finish(fig: go.Figure, title: str, height: int = 330) -> go.Figure:
    fig.update_layout(**theme.PLOTLY_LAYOUT, **theme.PLOTLY_AXES, height=height, title=title,
                      showlegend=bool(fig.layout.showlegend))
    return fig


def _station_bar(rows: list[dict], label: str, title: str, color: str) -> go.Figure:
    rows = list(reversed(rows))
    fig = go.Figure(go.Bar(
        x=[row["value"] for row in rows],
        y=[row["location"] for row in rows],
        orientation="h",
        marker_color=color,
        marker_line_width=0,
        hovertemplate="%{y}<br>" + label + " %{x:.1f}<extra></extra>",
    ))
    return _finish(fig, title, 340)


def _year_line(rows: list[dict], label: str, title: str, color: str) -> go.Figure:
    fig = go.Figure(go.Scatter(
        x=[row["year"] for row in rows],
        y=[row["value"] for row in rows],
        mode="lines+markers",
        line=dict(color=color, width=3),
        marker=dict(size=7, color="#eaf5ff", line=dict(color=color, width=2)),
        fill="tozeroy",
        fillcolor="rgba(79,214,255,0.08)",
        hovertemplate="%{x}<br>" + label + " %{y:.2f}<extra></extra>",
    ))
    fig = _finish(fig, title, 320)
    fig.update_xaxes(dtick=1, tickangle=0)
    return fig


def build_figures(data: dict) -> list[dict]:
    """Each section: a heading, a short intro and the figures that belong to it."""
    stations = [
        (_station_bar(data["station_max_temp"], "mean max temp", "Hottest stations · mean MaxTemp (°C)", theme.WARM),
         "Top 10 stations by average daily maximum; Katherine and Darwin lead the tropical north."),
        (_station_bar(data["station_min_temp"], "mean min temp", "Coldest stations · mean MinTemp (°C)", theme.ACCENT),
         "The 10 lowest average minima, all highland or southern sites."),
        (_station_bar(data["station_sunshine"], "mean sunshine", "Sunniest stations · mean sunshine (h)", theme.ACCENT_SOFT),
         "Average daily sunshine hours per station."),
        (_station_bar(data["station_humidity"], "mean humidity", "Most humid stations · mean AvgHumidity (%)", theme.ACCENT),
         "Average of the 9 am and 3 pm humidity readings."),
    ]

    years = [
        (_year_line(data["yearly_temp"], "mean AvgTemp", "Mean temperature per year (°C)", theme.WARM),
         "Yearly mean of the daily (min + max) / 2 temperature."),
        (_year_line(data["yearly_cloud"], "mean AvgCloud", "Mean cloud cover per year (oktas)", theme.ACCENT_SOFT),
         "Yearly mean of the 9 am and 3 pm cloud readings, 0–8 oktas."),
        (_year_line(data["yearly_humidity"], "mean AvgHumidity", "Mean humidity per year (%)", theme.ACCENT),
         "Yearly mean of the 9 am and 3 pm humidity readings."),
    ]

    freq = data["max_temp_freq"]
    freq_fig = go.Figure(go.Scatter(
        x=freq["temp"], y=freq["count"], mode="lines",
        line=dict(color=theme.ACCENT, width=2),
        fill="tozeroy", fillcolor="rgba(79,214,255,0.10)",
        hovertemplate="%{x:.1f} °C<br>%{y:,} days<extra></extra>",
    ))
    freq_fig = _finish(freq_fig, "Distribution of MaxTemp · days per temperature", 320)
    years.append((freq_fig, "How many days fall at each maximum temperature: a tight bell around 20–22 °C."))

    evap_hum = data["evap_vs_humidity"]
    evap_hum_fig = go.Figure(go.Scatter(
        x=evap_hum["x"], y=evap_hum["y"], mode="lines+markers",
        line=dict(color=theme.ACCENT, width=3), marker=dict(size=7, color="#eaf5ff"),
        customdata=evap_hum["count"],
        hovertemplate="AvgHumidity %{x:.0f}%<br>mean evaporation %{y:.2f} mm<br>%{customdata:,} days<extra></extra>",
    ))
    evap_hum_fig = _finish(evap_hum_fig, "Evaporation vs humidity", 320)

    evap_sun = data["evap_vs_sunshine"]
    evap_sun_fig = go.Figure(go.Scatter(
        x=evap_sun["x"], y=evap_sun["y"], mode="lines+markers",
        line=dict(color=theme.WARM, width=3), marker=dict(size=7, color="#eaf5ff"),
        customdata=evap_sun["count"],
        hovertemplate="Sunshine %{x:.1f} h<br>mean evaporation %{y:.2f} mm<br>%{customdata:,} days<extra></extra>",
    ))
    evap_sun_fig = _finish(evap_sun_fig, "Evaporation vs sunshine", 320)

    water = [
        (evap_hum_fig, "Mean evaporation for each 2-point humidity bin, so the line reads as a trend "
                       "instead of 140,000 overlapping points."),
        (evap_sun_fig, "Same idea by sunshine hours: drier air and more sun both lift evaporation."),
    ]

    counts = data["rain_counts"]
    rain_fig = go.Figure(go.Bar(
        x=counts["labels"], y=counts["counts"],
        marker_color=[DRY_COLOR, RAIN_COLOR], marker_line_width=0,
        text=[f"{v:,}" for v in counts["counts"]], textposition="outside",
        textfont=dict(color="#eaf5ff"),
        hovertemplate="%{x}<br>%{y:,} days<extra></extra>",
    ))
    rain_fig = _finish(rain_fig, "Did it rain tomorrow?", 320)

    rates = data["station_rain_rate"]
    rate_fig = go.Figure(go.Bar(
        x=[row["rate"] for row in rates][::-1],
        y=[row["location"] for row in rates][::-1],
        orientation="h",
        marker_color=RAIN_COLOR, marker_line_width=0,
        hovertemplate="%{y}<br>%{x:.1f}% of days<extra></extra>",
    ))
    rate_fig = _finish(rate_fig, "Top 15 stations by rain rate (%)", 400)

    water += [
        (rain_fig, f"{counts['counts'][1] / sum(counts['counts']) * 100:.1f}% of the "
                   f"{data['rows']:,} labelled days were followed by rain."),
        (rate_fig, "Share of days followed by rain, per station: the wetter coastal and "
                   "Tasmanian sites sit at the top."),
    ]

    month = data["rainfall_month"]
    month_fig = go.Figure(go.Scatter(
        x=[row["month"] for row in month], y=[row["value"] for row in month],
        mode="lines+markers", line=dict(color=theme.ACCENT, width=3),
        marker=dict(size=7, color="#eaf5ff"),
        hovertemplate="Month %{x}<br>mean rainfall %{y:.2f} mm<extra></extra>",
    ))
    month_fig = _finish(month_fig, "Mean rainfall by month (mm)", 320)
    month_fig.update_xaxes(dtick=1)

    week = data["rainfall_weekday"]
    week_fig = go.Figure(go.Bar(
        x=[row["day"] for row in week], y=[row["value"] for row in week],
        marker_color=theme.ACCENT_SOFT, marker_line_width=0,
        hovertemplate="%{x}<br>mean rainfall %{y:.2f} mm<extra></extra>",
    ))
    week_fig = _finish(week_fig, "Mean rainfall by day of week (mm)", 320)

    water += [
        (month_fig, "Winter months carry the rain; the curve peaks in the middle of the year."),
        (week_fig, "Averaged over 49 stations and 10 years, the day of the week barely moves rainfall."),
    ]

    kde = data["humidity_kde"]
    kde_fig = go.Figure(go.Scatter(
        x=kde["x"], y=kde["y"], mode="lines",
        line=dict(color=theme.ACCENT, width=3),
        fill="tozeroy", fillcolor="rgba(79,214,255,0.16)",
        hovertemplate="AvgHumidity %{x:.0f}%<br>density %{y:.4f}<extra></extra>",
    ))
    kde_fig = _finish(kde_fig, "Average humidity · density", 320)

    box = data["temp_box"]
    box_fig = go.Figure(go.Box(
        y=[], name="AvgTemp",
        q1=[box["q1"]], median=[box["median"]], q3=[box["q3"]],
        lowerfence=[box["low"]], upperfence=[box["high"]],
        mean=[box["mean"]], sd=[box["sd"]],
        boxpoints=False, marker_color=theme.ACCENT_SOFT, line=dict(color=theme.ACCENT),
        fillcolor="rgba(79,214,255,0.18)",
    ))
    box_fig = _finish(box_fig, "Average temperature · box plot (°C)", 320)

    violin_data = data["humidity_violin"]
    violin = go.Figure()
    for label, name, color, fill in (
        ("0", "No rain tomorrow", DRY_COLOR, "rgba(79,214,255,0.22)"),
        ("1", "Rain tomorrow", RAIN_COLOR, "rgba(255,209,102,0.22)"),
    ):
        series = violin_data[label]
        violin.add_trace(go.Violin(
            y=series["sample"], name=name,
            line_color=color, fillcolor=fill,
            points=False, box_visible=True, meanline_visible=True,
            hoveron="violins", hovertemplate=f"{name}<br>AvgHumidity %{{y:.0f}}%<extra></extra>",
        ))
    violin.update_layout(showlegend=True)
    violin = _finish(violin, "Humidity on dry vs rainy days", 360)

    distributions = [
        (kde_fig, "Kernel density of the average humidity: one broad hump around 55–65%."),
        (box_fig, f"Median {box['median']:.1f} °C, middle 50% between {box['q1']:.1f} and "
                  f"{box['q3']:.1f} °C; {box['outliers_low'] + box['outliers_high']:,} readings fall "
                  "outside the whiskers."),
        (violin, "Rainy days are visibly more humid: the rainy violin sits higher and is wider at "
                 "the top."),
    ]

    scatter = data["scatter_temp_humidity"]
    dry_x, dry_y, wet_x, wet_y = [], [], [], []
    for temp, hum, rain in zip(scatter["temp"], scatter["humidity"], scatter["rain"]):
        if rain:
            wet_x.append(temp)
            wet_y.append(hum)
        else:
            dry_x.append(temp)
            dry_y.append(hum)
    scatter_fig = go.Figure()
    scatter_fig.add_trace(go.Scattergl(
        x=dry_x, y=dry_y, mode="markers", name="No rain tomorrow",
        marker=dict(size=4, color="rgba(79,214,255,0.45)", line=dict(width=0)),
        hovertemplate="%{x:.1f} °C<br>%{y:.0f}% humidity<extra>No rain</extra>",
    ))
    scatter_fig.add_trace(go.Scattergl(
        x=wet_x, y=wet_y, mode="markers", name="Rain tomorrow",
        marker=dict(size=4, color="rgba(255,209,102,0.55)", line=dict(width=0)),
        hovertemplate="%{x:.1f} °C<br>%{y:.0f}% humidity<extra>Rain</extra>",
    ))
    scatter_fig.update_layout(showlegend=True, legend=dict(orientation="h", y=1.0, yanchor="bottom",
                                                          x=1, xanchor="right"))
    scatter_fig = _finish(scatter_fig, "Temperature vs humidity · 5,000-day sample", 420)

    rain_scatter = data["scatter_temp_rainfall"]
    line = rain_scatter["line"]
    reg_fig = go.Figure()
    reg_fig.add_trace(go.Scattergl(
        x=rain_scatter["temp"], y=rain_scatter["rainfall"], mode="markers", name="Days",
        marker=dict(size=4, color="rgba(79,214,255,0.35)", line=dict(width=0)),
        hovertemplate="%{x:.1f} °C<br>%{y:.1f} mm<extra></extra>",
    ))
    reg_fig.add_trace(go.Scatter(
        x=[line["x0"], line["x1"]], y=[line["y0"], line["y1"]], mode="lines", name="Least squares",
        line=dict(color=theme.DANGER, width=3),
        hovertemplate="fit: %{y:.2f} mm<extra></extra>",
    ))
    reg_fig.update_layout(showlegend=True, legend=dict(orientation="h", y=1.0, yanchor="bottom",
                                                      x=1, xanchor="right"))
    reg_fig = _finish(reg_fig, "Temperature vs rainfall · 5,000-day sample", 420)

    relationships = [
        (scatter_fig, "The same 5,000-day sample as the notebook (random_state=42), coloured by "
                      "the next day's label. Rainy days cluster in the humid half of the cloud."),
        (reg_fig, f"Daily rainfall against temperature: slope {line['slope']:.4f} mm per °C, "
                  f"r = {line['r']:.3f}. Temperature alone barely explains rainfall, which is why "
                  "the models lean on humidity, cloud and pressure."),
    ]

    return [
        {"title": "Stations", "intro": "Averages per weather station, from the 49 stations in the data.",
         "figures": stations},
        {"title": "Through the years", "intro": "Yearly averages and the temperature distribution.",
         "figures": years},
        {"title": "Rain and water", "intro": "How much it rains, where, and when.",
         "figures": water},
        {"title": "Distributions", "intro": "The shape of the temperature and humidity data.",
         "figures": distributions},
        {"title": "Relationships", "intro": "Two views of how the inputs move together.",
         "figures": relationships},
    ]


def render(st, data: dict | None = None) -> None:
    try:
        data = data if data is not None else load()
    except FileNotFoundError:
        st.warning("artifacts/viz_data.json is missing. Run `python build_viz_data.py` to create it.")
        return

    st.markdown('<div class="section-title">The notebook\'s <span>visualisations</span></div>',
                unsafe_allow_html=True)
    st.markdown(
        f"""
        <div class="glass">
          <h4>Every chart from the study, in the app</h4>
          <p class="hint">
            The same 19 figures the source notebook draws, rebuilt in Plotly from precomputed
            aggregates: {data['rows']:,} daily records from {data['locations']} Australian stations,
            {data['date_min']} to {data['date_max']}. Nothing is read from the raw CSV at runtime;
            <b>build_viz_data.py</b> does that once and writes <b>artifacts/viz_data.json</b>.
          </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    for section in build_figures(data):
        st.markdown(f'<div class="section-title">{section["title"]}</div>', unsafe_allow_html=True)
        st.caption(section["intro"])
        figures = section["figures"]
        for index in range(0, len(figures), 2):
            pair = figures[index:index + 2]
            columns = st.columns(len(pair), gap="large")
            for column, (figure, caption) in zip(columns, pair):
                with column:
                    st.plotly_chart(figure, use_container_width=True)
                    st.caption(caption)
