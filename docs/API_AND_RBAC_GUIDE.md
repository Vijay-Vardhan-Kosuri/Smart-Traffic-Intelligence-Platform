# API, RBAC & Data Science Documentation

## 1. Role & Permission Matrix

| Permission Code | Super Admin | Traffic Control Admin | Operations Officer | Road Safety Analyst | Data Scientist | Public Citizen |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `users.view` / `users.manage` / `roles.manage` | Yes | - | - | - | - | - |
| `cities.manage` | Yes | - | - | - | - | - |
| `cities.view` | Yes | Yes | Yes | Yes | Yes | Yes |
| `traffic.view_public` | Yes | Yes | Yes | Yes | Yes | Yes |
| `traffic.view_detailed` | Yes | Yes | Yes | Yes | Yes | - |
| `traffic.predict` / `forecast.view` | Yes | Yes | - | - | Yes | Yes |
| `accidents.view_public` | Yes | Yes | Yes | Yes | Yes | Yes |
| `accidents.view_detailed` | Yes | - | - | Yes | Yes | - |
| `accidents.analyze` / `accidents.predict` | Yes | - | - | Yes | Yes | - |
| `routes.recommend` | Yes | Yes | Yes | - | - | Yes |
| `maps.view_operational` | Yes | Yes | Yes | Yes | Yes | - |
| `datasets.view` / `datasets.upload` | Yes | - | - | - | Yes | - |
| `datasets.manage` | Yes | - | - | - | - | - |
| `ml.view` / `ml.train` | Yes | - | - | - | Yes | - |
| `ml.approve` | Yes | - | - | - | - | - |
| `alerts.view` | Yes | Yes | Yes | Yes | - | Yes |
| `incidents.report_public` | Yes | - | Yes | - | - | Yes |
| `incidents.operate` | Yes | Yes | Yes | - | - | - |
| `incidents.assign` | Yes | Yes | - | - | - | - |
| `reports.generate` | Yes | Yes | - | Yes | Yes | - |
| `audit.view` / `system.configure` | Yes | - | - | - | - | - |

---

## 2. Machine Learning Methodology & Anti-Leakage Safeguards

1. **Congestion Regression (`apps/ml_models/pipeline.py`)**:
   - Models: `RandomForestRegressor` and `XGBRegressor` inside a Scikit-learn `ColumnTransformer` + `Pipeline` (`StandardScaler` for numeric features, `OneHotEncoder(handle_unknown="ignore")` for road type and weather).
   - Split: Strict **Chronological 80/20 Train-Test Split** sorted by `observed_at` so future observations never leak into training.
   - Metrics: `MAE`, `MSE`, `RMSE`, `R²`.

2. **Accident Risk Classification (`apps/ml_models/pipeline.py`)**:
   - Models: `LogisticRegression` (`class_weight="balanced"`), `RandomForestClassifier`, `XGBClassifier`.
   - Features: Segment ID, hour of day, day of week, lanes, speed limit, traffic volume, historical segment accident density, road type, weather, lighting, junction type, road surface condition.
   - Metrics: `Accuracy`, `Precision`, `Recall`, `F1-score`, `ROC-AUC`, `Confusion Matrix`.

3. **Peak Traffic Forecasting (`apps/ml_models/pipeline.py`)**:
   - Model: `statsmodels.tsa.holtwinters.ExponentialSmoothing` with 24-hour diurnal seasonality.
   - Outputs: Hourly, daily, and weekly forecasts with 95% confidence intervals (`lower_ci`, `upper_ci`) and `MAE`, `RMSE`, `MAPE`.

4. **Geospatial Hotspot Detection (`apps/accidents/clustering.py`)**:
   - Algorithms: `DBSCAN` (Haversine metric on radian coordinates) and `K-Means` with `GeoPandas` + `Shapely` convex-hull boundary generation (`polygon_geojson`).

5. **Alternative Route Recommendation (`apps/routing/engine.py`)**:
   - Penalty-diversified Dijkstra shortest-path search over Vijayawada's 18-segment OpenStreetMap corridor graph.
   - Supports criteria: `balanced`, `fastest`, `lowest_congestion`, `safest`, factoring active `Incident` closures and delays.
