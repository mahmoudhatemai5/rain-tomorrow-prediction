# Rain Tomorrow — weatherAUS

An interactive deployment of a daily-weather classification study: predicting whether it
will rain tomorrow at Australian weather stations, using the weatherAUS dataset.

Random Forest and XGBoost are trained on one shared preprocessing pipeline and
served through a Streamlit app with a live prediction form, a model comparison, feature
importance and dataset insights.

## Dataset

**Rain in Australia** (weatherAUS) — 145,460 daily observations from 49 Australian stations,
1 November 2007 to 25 June 2017, 23 columns.

The raw CSV is not committed here. Download it from Kaggle
(`jsphyg/weather-dataset-rattle-package`) and place it next to the scripts as
`weatherAUS.csv` to rebuild the artifacts.

## Pipeline

The preprocessing reproduces the source notebook step by step:

1. `RainTomorrow` mapped to 1/0, `Date` expanded into year, month, day and weekday parts.
2. Engineered features `AvgTemp`, `AvgCloud`, `AvgHumidity` added; rows without a
   `RainTomorrow` label dropped.
3. Feature set drops the calendar columns and the two temperature/humidity averages that
   duplicate other inputs, keeping 22 raw inputs.
4. Stratified 80/20 split, `random_state=42` (116,368 train / 29,092 test rows).
5. Numeric imputation per column: mean where skew is within ±0.5, median otherwise.
6. Most-frequent imputation for the five categorical columns.
7. Ordinal encoding of `RainToday`, then one-hot encoding of `Location`, `WindGustDir`,
   `WindDir9am`, `WindDir3pm` and `RainToday` — 116 columns after encoding.
8. `RobustScaler` over every numeric column.

## Models and results

Measured on the held-out 29,092 days:

| Model | Parameters | Accuracy | ROC-AUC | Precision (w) | Recall (w) | F1 (w) |
| --- | --- | --- | --- | --- | --- | --- |
| XGBoost | 500 rounds, lr 0.1, depth 6 | 0.8646 | 0.8961 | 0.8573 | 0.8646 | 0.8568 |
| Random Forest | 200 trees | 0.8596 | 0.8856 | 0.8524 | 0.8596 | 0.8475 |

XGBoost ranks rainy days best (ROC-AUC 0.896) and leads on accuracy; Random Forest is a close
second (0.886 ROC-AUC). Both are served by the app, and either can score a forecast.

## App

- **Forecast** — 21 station readings, pre-filled with the chosen station's historical
  medians, scored by the selected model. Shows the probability, a risk band and how both
  models score the same observation.
- **Model comparison** — held-out metrics, accuracy/AUC chart and a confusion matrix per model.
- **Feature importance** — top 15 native importances per model.
- **Insights** — rain rate by month, station, afternoon humidity, sunshine hours, plus the
  "did it rain today" signal.
- **Data explorer** — the source notebook's 19 exploratory charts, rebuilt in Plotly: station
  rankings, yearly trends, the temperature distribution, evaporation against humidity and
  sunshine, rainfall by month and weekday, humidity density, box and violin plots, and the
  5,000-day scatter samples. Every figure is drawn from precomputed aggregates in
  `artifacts/viz_data.json`, so the app never reads the raw CSV at runtime.

The visual layer is a CSS-animated rainy night: three tiled rain layers drifting at
different speeds over a navy gradient, with glass surfaces for every panel. Animations
respect `prefers-reduced-motion`.

## Repository layout

```
app.py                       Streamlit interface
eda.py                       Data explorer tab (Plotly figures)
pipeline.py                  preprocessing and inference for one observation
theme.py                     animated background and glass styling
build_viz_data.py            one-off script: CSV -> artifacts/viz_data.json
requirements.txt
artifacts/
  app_data.json              metrics, importances, insights, form defaults
  viz_data.json              precomputed aggregates for the 19 exploratory charts
  preprocess.joblib          fitted imputers, encoders and scaler
  xgboost.joblib
  random_forest.part-00..03  the 94 MB forest, split into four parts
```

The Random Forest artifact is stored in four parts because GitHub's web upload accepts at
most 25 MB per file; `app.py` concatenates the parts in memory and loads the model
unchanged.

## Repository layout

`streamlit_app.py` is the Streamlit Cloud entry point; it runs `app.py`, which holds the
whole UI. `weatherAUS_deployment.ipynb` is the notebook the artifacts were built from, and
`weatherAUS.csv` is the raw dataset, so the repo can be re-run end to end after a clone.

`weather_clean_eda.ipynb` is the cleaned exploratory notebook behind the Data explorer
tab: it reads `wheather_clean.csv`, the author's cleaned copy of the data, which is not
committed here.

The Data explorer reads `artifacts/viz_data.json`. To rebuild it after changing the data,
run `python build_viz_data.py` once: it reads `wheather_clean.csv` when present (otherwise
`weatherAUS.csv`), applies the notebook's cleaning steps and writes the aggregates.

## Run locally

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Notes and limitations

- Rain tomorrow depends on tomorrow's weather. The features are today's observations, so
  the ceiling on accuracy is set by the data, not the models.
- The notebook's MLflow cell retrains the same algorithms with slightly different
  hyperparameters (XGBoost 200 rounds at lr 0.05). This deployment uses the hyperparameters
  from the model-comparison cells, which is what the notebook's headline numbers come from.
- The notebook ordains `RainToday` before one-hot encoding it, so the ordinal step is
  redundant; the one-hot columns are what the models see. The behaviour is preserved here.
- XGBoost probabilities can shift by small amounts between library versions; the version
  used to build the artifacts is pinned in `requirements.txt`.
- The Random Forest in the notebook is instantiated without `random_state`; the artifact
  here fixes it at 42, which reproduces the notebook's MLflow run exactly.
