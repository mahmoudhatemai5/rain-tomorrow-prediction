"""Rain tomorrow — an interactive deployment of the weatherAUS notebook.

Random Forest and XGBoost trained on the same preprocessing pipeline
used in the source notebook. Australian daily weather observations, 2007-2017.
"""

from __future__ import annotations

import io
import re
import json
from pathlib import Path

import joblib
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import eda
import theme
from pipeline import build_feature_frame, risk_band

ART = Path(__file__).parent / "artifacts"

MODEL_KEYS = {"Random Forest": "random_forest", "XGBoost": "xgboost"}
MODEL_ORDER = ["XGBoost", "Random Forest"]
MODEL_BLURB = {
    "XGBoost": "Gradient-boosted trees, 500 rounds, depth 6.",
    "Random Forest": "200 fully grown trees, averaged.",
}

st.set_page_config(
    page_title="Rain Tomorrow · weatherAUS",
    page_icon="🌧",
    layout="wide",
    initial_sidebar_state="collapsed",
)
theme.inject(st)


@st.cache_data(show_spinner=False)
def load_data():
    return json.loads(resolve_artifact("app_data", ".json").read_text())


@st.cache_resource(show_spinner=False)
def load_preprocessor():
    return joblib.load(resolve_artifact("preprocess"))


def resolve_artifact(stem: str, suffix: str = ".joblib") -> Path:
    """Exact name first, then any suffixed copy (the web uploader duplicates names)."""
    exact = ART / f"{stem}{suffix}"
    if exact.exists():
        return exact
    candidates = sorted(ART.glob(f"{stem}*{suffix}"), key=lambda path: path.stat().st_size)
    return candidates[0] if candidates else exact


RF_PARTS = 4  # the forest is stored as four uploaded parts


def forest_parts() -> list[Path]:
    """The four uploaded pieces, one per part index.

    GitHub's uploader can suffix a repeated file name, so parts are grouped by
    their trailing index instead of relying on the exact name.
    """
    by_index: dict[str, Path] = {}
    for path in ART.glob("random_forest*.part-*"):
        digits = re.sub(r"\D", "", path.name.rsplit("part-", 1)[-1])
        if digits:
            by_index.setdefault(f"{int(digits):02d}", path)
    return [by_index[index] for index in sorted(by_index)]


def artifact_exists(model_key: str) -> bool:
    """True only when every piece of the artifact is present."""
    if resolve_artifact(model_key).exists():
        return True
    return len(forest_parts()) >= RF_PARTS


@st.cache_resource(show_spinner=False)
def load_model(model_key: str):
    try:
        single = resolve_artifact(model_key)
        if single.exists():
            return joblib.load(single)
        parts = forest_parts()
        if parts:
            buffer = io.BytesIO()
            for part in parts:
                buffer.write(part.read_bytes())
            buffer.seek(0)
            return joblib.load(buffer)
    except Exception:
        return None
    return None


data = load_data()
metrics = data["metrics"]
importances = data["feature_importance"]
insights = data["insights"]
defaults = data["location_defaults"]
options = data["form_options"]
selectable = [name for name in MODEL_ORDER if artifact_exists(MODEL_KEYS[name])] or ["XGBoost"]
prep = load_preprocessor()

best_model = max(metrics, key=lambda m: metrics[m]["roc_auc"])

# --------------------------------------------------------------------------- hero
st.markdown(
    f"""
    <div class="hero">
      <div class="eyebrow">weatherAUS · daily observations · 2007–2017</div>
      <h1>Will it rain tomorrow?</h1>
      <p>Two tree-based classifiers trained on {insights['rows']:,} daily weather records
      from {insights['locations']} Australian stations. Enter a day's observations to estimate
      the probability of rain the following day.</p>
    </div>
    <div class="chips">
      <div class="chip"><div class="k">Training records</div><div class="v">{insights['rows']:,}</div></div>
      <div class="chip"><div class="k">Rain tomorrow</div><div class="v">{insights['rain_rate']*100:.1f}%<small>of days</small></div></div>
      <div class="chip"><div class="k">Best ROC-AUC</div><div class="v">{metrics[best_model]['roc_auc']:.3f}<small>{best_model}</small></div></div>
      <div class="chip"><div class="k">Features after encoding</div><div class="v">{len(prep['feature_columns'])}</div></div>
    </div>
    """,
    unsafe_allow_html=True,
)

tab_forecast, tab_models, tab_drivers, tab_insights, tab_eda = st.tabs(
    ["Forecast", "Model comparison", "Feature importance", "Insights", "Data explorer"]
)

# ----------------------------------------------------------------------- forecast
with tab_forecast:
    left, right = st.columns([1.65, 1], gap="large")

    with left:
        with st.form("forecast_form"):
            location = st.selectbox(
                "Weather station",
                options["locations"],
                index=options["locations"].index("Sydney"),
                help="Defaults below are the station's historical medians.",
            )
            station = defaults[location]
            num = station["numeric"]
            cat = station["categorical"]
            key = location.replace(" ", "_")

            def number(field: str, label: str, step: float = 0.1) -> float:
                bounds = options["numeric_ranges"][field]
                return st.number_input(
                    label,
                    min_value=float(round(bounds["min"] - 1, 1)),
                    max_value=float(round(bounds["max"] + 1, 1)),
                    value=float(round(num.get(field, bounds["median"]), 1)),
                    step=step,
                    format="%.1f",
                    key=f"{field}_{key}",
                )

            with st.expander("Temperature", expanded=True):
                c1, c2 = st.columns(2)
                with c1:
                    min_temp = number("MinTemp", "Minimum temperature (°C)")
                    temp9 = number("Temp9am", "Temperature at 9 am (°C)")
                with c2:
                    max_temp = number("MaxTemp", "Maximum temperature (°C)")
                    temp3 = number("Temp3pm", "Temperature at 3 pm (°C)")

            with st.expander("Moisture and cloud", expanded=True):
                c1, c2 = st.columns(2)
                with c1:
                    humidity9 = number("Humidity9am", "Humidity at 9 am (%)")
                    cloud9 = number("Cloud9am", "Cloud cover at 9 am (oktas)")
                with c2:
                    humidity3 = number("Humidity3pm", "Humidity at 3 pm (%)")
                    cloud3 = number("Cloud3pm", "Cloud cover at 3 pm (oktas)")

            with st.expander("Wind", expanded=False):
                c1, c2 = st.columns(2)
                with c1:
                    gust_dir = st.selectbox("Strongest gust direction", options["wind_directions"],
                                            index=options["wind_directions"].index(cat["WindGustDir"]),
                                            key=f"gustdir_{key}")
                    gust_speed = number("WindGustSpeed", "Strongest gust speed (km/h)")
                    wind9_dir = st.selectbox("Wind direction at 9 am", options["wind_directions"],
                                             index=options["wind_directions"].index(cat["WindDir9am"]),
                                             key=f"wind9dir_{key}")
                    wind9 = number("WindSpeed9am", "Wind speed at 9 am (km/h)")
                with c2:
                    wind3_dir = st.selectbox("Wind direction at 3 pm", options["wind_directions"],
                                             index=options["wind_directions"].index(cat["WindDir3pm"]),
                                             key=f"wind3dir_{key}")
                    wind3 = number("WindSpeed3pm", "Wind speed at 3 pm (km/h)")

            with st.expander("Pressure, sunshine and rainfall", expanded=False):
                c1, c2 = st.columns(2)
                with c1:
                    pressure9 = number("Pressure9am", "Pressure at 9 am (hPa)")
                    sunshine = number("Sunshine", "Sunshine hours")
                    rainfall = number("Rainfall", "Rainfall today (mm)")
                with c2:
                    pressure3 = number("Pressure3pm", "Pressure at 3 pm (hPa)")
                    evaporation = number("Evaporation", "Evaporation (mm)")

            rain_today = st.radio("Did it rain today?", options["rain_today"],
                                  index=options["rain_today"].index(cat["RainToday"]),
                                  horizontal=True, key=f"raintoday_{key}")

            model_choice = st.selectbox(
                "Scoring model", selectable, index=0,
                help="Both models share the same preprocessing.",
            )
            submitted = st.form_submit_button("Predict")

    values = {
        "Location": location,
        "MinTemp": min_temp,
        "MaxTemp": max_temp,
        "Rainfall": rainfall,
        "Evaporation": evaporation,
        "Sunshine": sunshine,
        "WindGustDir": gust_dir,
        "WindGustSpeed": gust_speed,
        "WindDir9am": wind9_dir,
        "WindDir3pm": wind3_dir,
        "WindSpeed9am": wind9,
        "WindSpeed3pm": wind3,
        "Humidity9am": humidity9,
        "Humidity3pm": humidity3,
        "Pressure9am": pressure9,
        "Pressure3pm": pressure3,
        "Cloud9am": cloud9,
        "Cloud3pm": cloud3,
        "Temp9am": temp9,
        "Temp3pm": temp3,
        "RainToday": rain_today,
    }

    if submitted:
        st.session_state["forecast"] = {"values": values, "model": model_choice}

    active = st.session_state.get("forecast")

    with right:
        if not active:
            st.markdown(
                """
                <div class="glass result">
                  <div class="label">Chance of rain tomorrow</div>
                  <div class="value" style="color:#8ad9ff">--</div>
                  <div class="meta" style="margin-top:14px">
                    Set the observation on the left and press <b>Predict</b>.<br>
                    The forecast is scored by the model you choose there.
                  </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        else:
            picked_model = active["model"]
            with st.spinner("Scoring the observation…"):
                frame = build_feature_frame(active["values"], prep)
                model = load_model(MODEL_KEYS[picked_model])
                if model is None:
                    st.error(
                        f"{picked_model} could not be loaded from the deployed artifacts. "
                        "Pick another model above and the page keeps working."
                    )
                    st.stop()
                probability = float(model.predict_proba(frame)[0, 1])
            band_label, band = risk_band(probability)
            st.markdown(
                f"""
                <div class="glass result">
                  <div class="label">Chance of rain tomorrow</div>
                  <div class="value {band}">{probability*100:.1f}%</div>
                  <div class="band {band}">{band_label}</div>
                  <div class="track"><span class="{band}" style="width:{min(probability*100,100):.1f}%"></span></div>
                  <div class="meta">
                    Scored by <b>{picked_model}</b> · ROC-AUC {metrics[picked_model]['roc_auc']:.3f}<br>
                    {MODEL_BLURB[picked_model]}
                  </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

            rows = []
            for name in MODEL_ORDER:
                if name == picked_model:
                    prob = probability
                else:
                    other = load_model(MODEL_KEYS[name])
                    if other is None:
                        continue
                    prob = float(other.predict_proba(frame)[0, 1])
                rows.append({"Model": name, "Rain probability": f"{prob*100:.1f}%"})
            st.markdown('<div class="divider"></div>', unsafe_allow_html=True)
            st.markdown('<div class="section-title">All models on this <span>observation</span></div>',
                        unsafe_allow_html=True)
            st.dataframe(pd.DataFrame(rows), hide_index=True, use_container_width=True)
            st.caption(
                "Every input is required by the notebook's feature set. Missing readings in the "
                "original data are imputed with the training medians."
            )

# ------------------------------------------------------------------------- models
with tab_models:
    st.markdown('<div class="section-title">Held-out performance · <span>29,092 test days</span></div>',
                unsafe_allow_html=True)
    table = pd.DataFrame(
        [
            {
                "Model": name,
                "Accuracy": metrics[name]["accuracy"],
                "ROC-AUC": metrics[name]["roc_auc"],
                "Precision": metrics[name]["precision_weighted"],
                "Recall": metrics[name]["recall_weighted"],
                "F1": metrics[name]["f1_weighted"],
            }
            for name in MODEL_ORDER
        ]
    )
    st.dataframe(
        table,
        hide_index=True,
        use_container_width=True,
        column_config={
            c: st.column_config.NumberColumn(c, format="%.4f")
            for c in ["Accuracy", "ROC-AUC", "Precision", "Recall", "F1"]
        },
    )

    c1, c2 = st.columns(2, gap="large")
    with c1:
        chart = go.Figure()
        for metric_name, color in (("accuracy", theme.ACCENT), ("roc_auc", theme.WARM)):
            chart.add_trace(go.Bar(
                name=metric_name.replace("_", "-").upper(),
                x=MODEL_ORDER,
                y=[metrics[m][metric_name] for m in MODEL_ORDER],
                marker_color=color,
                marker_line_width=0,
                hovertemplate="%{x}<br>%{y:.4f}<extra></extra>",
            ))
        chart.update_layout(**theme.PLOTLY_LAYOUT, **theme.PLOTLY_AXES, barmode="group", height=330,
                            title="Accuracy and ROC-AUC", legend=dict(orientation="h", y=1.0, yanchor="bottom", x=1, xanchor="right"))
        chart.update_yaxes(range=[0.75, 0.95])
        st.plotly_chart(chart, use_container_width=True)

    with c2:
        picked = st.selectbox("Confusion matrix for", MODEL_ORDER, key="cm_model")
        m = metrics[picked]
        matrix = [[m["true_negative"], m["false_positive"]], [m["false_negative"], m["true_positive"]]]
        heat = go.Figure(go.Heatmap(
            z=matrix,
            x=["Predicted no rain", "Predicted rain"],
            y=["Actually no rain", "Actually rain"],
            colorscale=[[0, "rgba(12,24,44,0.9)"], [1, theme.ACCENT]],
            text=[[f"{v:,}" for v in row] for row in matrix],
            texttemplate="%{text}",
            textfont=dict(size=15, color="#eaf5ff"),
            showscale=False,
            hovertemplate="%{y} · %{x}<br>%{z:,} days<extra></extra>",
        ))
        heat.update_layout(**theme.PLOTLY_LAYOUT, **theme.PLOTLY_AXES, height=380, title=f"{picked} on the test split")
        st.plotly_chart(heat, use_container_width=True)

    st.caption(
        "Same 80/20 stratified split (random_state=42) as the notebook. Precision, recall and F1 "
        "are weighted by class support, matching the notebook's MLflow run."
    )

# ------------------------------------------------------------------------- drivers
with tab_drivers:
    st.markdown('<div class="section-title">What drives the <span>prediction</span></div>',
                unsafe_allow_html=True)
    pick = st.selectbox("Model", MODEL_ORDER, key="imp_model")
    top = pd.DataFrame(importances[MODEL_KEYS[pick]]).head(15).iloc[::-1]
    labels = [f.replace("_", " ").replace("Location ", "Station: ") for f in top["feature"]]
    bar = go.Figure(go.Bar(
        x=top["importance"],
        y=labels,
        orientation="h",
        marker_color=theme.ACCENT,
        marker_line_width=0,
        hovertemplate="%{y}<br>importance %{x:.4f}<extra></extra>",
    ))
    bar.update_layout(**theme.PLOTLY_LAYOUT, **theme.PLOTLY_AXES, height=460, title=f"Top 15 features · {pick}")
    st.plotly_chart(bar, use_container_width=True)
    st.caption(
        "Importance is the model's own measure (impurity-based for the forest, gain-based for the "
        "boosted trees). One-hot columns appear per category, so a single station or wind direction "
        "shows up as its own feature."
    )

# ------------------------------------------------------------------------ insights
with tab_insights:
    st.markdown('<div class="section-title">What the <span>data</span> says</div>',
                unsafe_allow_html=True)

    c1, c2 = st.columns(2, gap="large")
    with c1:
        monthly = pd.DataFrame(insights["monthly"]).sort_values("month")
        line = go.Figure(go.Scatter(
            x=monthly["month"], y=monthly["rain_rate"] * 100, mode="lines+markers",
            line=dict(color=theme.ACCENT, width=3), marker=dict(size=7, color="#eaf5ff"),
            fill="tozeroy", fillcolor="rgba(79,214,255,0.10)",
            hovertemplate="Month %{x}<br>%{y:.1f}% of days<extra></extra>",
        ))
        line.update_layout(**theme.PLOTLY_LAYOUT, **theme.PLOTLY_AXES, height=320, title="Rain tomorrow by month")
        line.update_xaxes(dtick=1)
        st.plotly_chart(line, use_container_width=True)

    with c2:
        humidity = pd.DataFrame(insights["humidity3pm"])
        hum = go.Figure(go.Bar(
            x=humidity["bin"], y=humidity["rain_rate"] * 100,
            marker_color=[theme.ACCENT_SOFT if r < 0.5 else theme.ACCENT for r in humidity["rain_rate"]],
            marker_line_width=0,
            hovertemplate="Humidity %{x}<br>%{y:.1f}% of days<extra></extra>",
        ))
        hum.update_layout(**theme.PLOTLY_LAYOUT, **theme.PLOTLY_AXES, height=320,
                          title="Rain tomorrow by 3 pm humidity (%)")
        st.plotly_chart(hum, use_container_width=True)

    c3, c4 = st.columns(2, gap="large")
    with c3:
        loc = pd.DataFrame(insights["by_location"]).sort_values("rain_rate", ascending=False).head(12)
        station_bar = go.Figure(go.Bar(
            x=loc["rain_rate"] * 100, y=loc["location"], orientation="h",
            marker_color=theme.ACCENT, marker_line_width=0,
            hovertemplate="%{y}<br>%{x:.1f}% of days<extra></extra>",
        ))
        station_bar.update_layout(**theme.PLOTLY_LAYOUT, **theme.PLOTLY_AXES, height=360,
                                  title="Wettest stations")
        station_bar.update_yaxes(autorange="reversed")
        st.plotly_chart(station_bar, use_container_width=True)

    with c4:
        sunshine = pd.DataFrame(insights["sunshine"])
        sun = go.Figure(go.Bar(
            x=sunshine["bin"], y=sunshine["rain_rate"] * 100,
            marker_color=theme.WARM, marker_line_width=0,
            hovertemplate="Sunshine %{x} h<br>%{y:.1f}% of days<extra></extra>",
        ))
        sun.update_layout(**theme.PLOTLY_LAYOUT, **theme.PLOTLY_AXES, height=360,
                          title="Rain tomorrow by sunshine hours")
        st.plotly_chart(sun, use_container_width=True)

    rain_today_yes = insights["rain_today"].get("Yes", 0)
    rain_today_no = insights["rain_today"].get("No", 0)
    st.markdown(
        f"""
        <div class="glass">
          <h4>Reading the signal</h4>
          <p class="hint">
            {insights['rain_rate']*100:.1f}% of days in the dataset are followed by rain. The
            single strongest everyday clue is today's weather: rain follows a wet day
            <b>{rain_today_yes*100:.0f}%</b> of the time versus <b>{rain_today_no*100:.0f}%</b>
            after a dry one, and afternoon humidity and low pressure push the odds up sharply.
            Accuracy around {metrics[best_model]['accuracy']*100:.0f}% is a modest gain over always
            answering "no", which is why the ROC-AUC of {metrics[best_model]['roc_auc']:.3f} is the
            number to read: it measures how well the models rank rainy days above dry ones.
          </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

# -------------------------------------------------------------------- data explorer
with tab_eda:
    eda.render(st)

st.markdown(
    f"""
    <p style="text-align:center; color:#6f86a6; font-size:0.76rem; margin-top:26px;">
      Data: weatherAUS · daily observations from {insights['locations']} Australian stations,
      {insights['date_min']} to {insights['date_max']} · model artifacts built from the notebook pipeline
    </p>
    """,
    unsafe_allow_html=True,
)
