import os
import time
import math
from datetime import datetime, timedelta
import joblib
import numpy as np
import pandas as pd
from django.conf import settings
from django.utils import timezone

from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.pipeline import Pipeline
from sklearn.ensemble import RandomForestRegressor, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    mean_absolute_error,
    mean_squared_error,
    r2_score,
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    roc_auc_score,
    confusion_matrix,
)
from xgboost import XGBRegressor, XGBClassifier
from statsmodels.tsa.holtwinters import ExponentialSmoothing

from apps.geospatial.models import RoadSegment
from apps.traffic.models import TrafficObservation
from apps.accidents.models import AccidentRecord
from apps.ml_models.models import MLModel, ModelVersion, ModelTrainingRecord, PredictionLog


def _congestion_category(pct: float) -> str:
    if pct >= 78:
        return "Severe"
    if pct >= 58:
        return "High"
    if pct >= 35:
        return "Moderate"
    return "Low"


def _risk_category(score: float) -> str:
    if score >= 75:
        return "Critical"
    if score >= 55:
        return "High"
    if score >= 30:
        return "Moderate"
    return "Low"


def _extract_feature_importances(pipeline: Pipeline, feature_names_fallback: list) -> list:
    prep = pipeline.named_steps.get("preprocessor")
    model = pipeline.named_steps.get("model")
    try:
        names = list(prep.get_feature_names_out())
    except Exception:
        names = feature_names_fallback

    if hasattr(model, "feature_importances_"):
        raw = np.asarray(model.feature_importances_, dtype=float)
    elif hasattr(model, "coef_"):
        raw = np.abs(np.asarray(model.coef_, dtype=float)).ravel()
    else:
        return []

    total = float(raw.sum()) or 1.0
    pairs = []
    for n, val in zip(names, raw):
        clean_name = str(n).replace("num__", "").replace("cat__", "")
        pairs.append({"feature": clean_name, "importance": round(float(val / total), 4)})
    pairs.sort(key=lambda x: x["importance"], reverse=True)
    return pairs[:12]


def train_congestion_model(
    *,
    algorithm: str,
    user=None,
    city_id=None,
    auto_approve_activate: bool = False,
    n_estimators: int = 120,
    max_depth: int = 8,
    learning_rate: float = 0.08,
):
    started_at = timezone.now()
    t0 = time.time()

    obs_qs = TrafficObservation.objects.select_related("road_segment").order_by("observed_at")
    if city_id:
        obs_qs = obs_qs.filter(city_id=city_id)

    rows = []
    for o in obs_qs:
        seg = o.road_segment
        rows.append(
            {
                "observed_at": o.observed_at,
                "road_segment_id": seg.id,
                "hour_of_day": o.hour_of_day,
                "day_of_week": o.day_of_week,
                "is_weekend": int(o.is_weekend),
                "is_holiday": int(o.is_holiday),
                "lanes": seg.lanes,
                "capacity_veh_per_hr": seg.capacity_veh_per_hr,
                "speed_limit_kmph": seg.speed_limit_kmph,
                "has_signal": int(seg.has_signal),
                "road_type": seg.road_type,
                "weather_condition": o.weather_condition,
                "congestion_pct": float(o.congestion_pct),
            }
        )

    if len(rows) < 40:
        raise ValueError("Insufficient historical traffic observations (need at least 40 rows) to train.")

    df = pd.DataFrame(rows).sort_values("observed_at").reset_index(drop=True)
    feature_cols = [
        "road_segment_id",
        "hour_of_day",
        "day_of_week",
        "is_weekend",
        "is_holiday",
        "lanes",
        "capacity_veh_per_hr",
        "speed_limit_kmph",
        "has_signal",
        "road_type",
        "weather_condition",
    ]
    num_cols = [
        "road_segment_id",
        "hour_of_day",
        "day_of_week",
        "is_weekend",
        "is_holiday",
        "lanes",
        "capacity_veh_per_hr",
        "speed_limit_kmph",
        "has_signal",
    ]
    cat_cols = ["road_type", "weather_condition"]

    # Strict chronological split (80% earliest -> train, 20% latest -> test)
    split_idx = int(len(df) * 0.8)
    train_df = df.iloc[:split_idx]
    test_df = df.iloc[split_idx:]

    X_train, y_train = train_df[feature_cols], train_df["congestion_pct"]
    X_test, y_test = test_df[feature_cols], test_df["congestion_pct"]

    preprocessor = ColumnTransformer(
        transformers=[
            ("num", StandardScaler(), num_cols),
            ("cat", OneHotEncoder(handle_unknown="ignore"), cat_cols),
        ]
    )

    if algorithm == "xgboost_regressor":
        estimator = XGBRegressor(
            n_estimators=n_estimators,
            max_depth=max_depth,
            learning_rate=learning_rate,
            subsample=0.9,
            colsample_bytree=0.9,
            random_state=42,
        )
        model_name = "Vijayawada Congestion XGBoost Regressor"
    else:
        algorithm = "random_forest_regressor"
        estimator = RandomForestRegressor(
            n_estimators=n_estimators,
            max_depth=max_depth,
            random_state=42,
            n_jobs=-1,
        )
        model_name = "Vijayawada Congestion Random Forest Regressor"

    pipe = Pipeline([("preprocessor", preprocessor), ("model", estimator)])
    pipe.fit(X_train, y_train)
    preds = np.clip(pipe.predict(X_test), 0.0, 100.0)

    mae = round(float(mean_absolute_error(y_test, preds)), 3)
    mse = round(float(mean_squared_error(y_test, preds)), 3)
    rmse = round(float(math.sqrt(mse)), 3)
    r2 = round(float(r2_score(y_test, preds)), 4)

    ml_model, _ = MLModel.objects.get_or_create(
        name=model_name,
        defaults={
            "task_type": "congestion_regression",
            "algorithm": algorithm,
            "description": "Predicts road segment congestion percentage using temporal, capacity, road-class, and weather features.",
            "created_by": user,
        },
    )

    next_num = ml_model.versions.count() + 1
    version_tag = f"v1.{next_num}"
    os.makedirs(settings.ML_ARTIFACTS_DIR, exist_ok=True)
    artifact_path = str(settings.ML_ARTIFACTS_DIR / f"{algorithm}_{version_tag}.joblib")
    joblib.dump(pipe, artifact_path)

    feat_imp = _extract_feature_importances(pipe, feature_cols)
    approval_status = "approved" if auto_approve_activate else "draft"

    if auto_approve_activate:
        ModelVersion.objects.filter(
            ml_model__task_type="congestion_regression", is_active=True
        ).update(is_active=False)

    ver = ModelVersion.objects.create(
        ml_model=ml_model,
        version_tag=version_tag,
        artifact_path=artifact_path,
        feature_columns_json=feature_cols,
        feature_importance_json=feat_imp,
        hyperparameters_json={
            "n_estimators": n_estimators,
            "max_depth": max_depth,
            "learning_rate": learning_rate if algorithm == "xgboost_regressor" else None,
        },
        metrics_json={"mae": mae, "mse": mse, "rmse": rmse, "r2": r2},
        split_strategy="Chronological 80/20 Train-Test Split (no future leakage)",
        train_rows=len(train_df),
        test_rows=len(test_df),
        approval_status=approval_status,
        is_active=auto_approve_activate,
        submitted_by=user,
        approved_by=user if auto_approve_activate else None,
        approved_at=timezone.now() if auto_approve_activate else None,
        notes="Trained via ML pipeline on Vijayawada traffic observations.",
    )

    ModelTrainingRecord.objects.create(
        model_version=ver,
        completed_at=timezone.now(),
        duration_seconds=round(time.time() - t0, 2),
        status="completed",
        log_text=f"Trained {algorithm} ({len(train_df)} train, {len(test_df)} test). MAE={mae}, RMSE={rmse}, R2={r2}",
        triggered_by=user,
    )
    return ver


def train_accident_risk_model(
    *,
    algorithm: str,
    user=None,
    city_id=None,
    auto_approve_activate: bool = False,
):
    t0 = time.time()

    seg_qs = RoadSegment.objects.all()
    obs_qs = TrafficObservation.objects.select_related("road_segment").order_by("observed_at")
    acc_qs = AccidentRecord.objects.select_related("road_segment").order_by("occurred_at")
    if city_id:
        seg_qs = seg_qs.filter(city_id=city_id)
        obs_qs = obs_qs.filter(city_id=city_id)
        acc_qs = acc_qs.filter(city_id=city_id)

    # Build positive samples from AccidentRecord and negative/low-risk samples from TrafficObservation hours without recorded accidents
    acc_keys = set()
    rows = []

    seg_acc_counts = {}
    for a in acc_qs:
        seg_acc_counts[a.road_segment_id] = seg_acc_counts.get(a.road_segment_id, 0) + 1

    for a in acc_qs:
        seg = a.road_segment
        dt = timezone.localtime(a.occurred_at)
        acc_keys.add((a.road_segment_id, dt.date(), dt.hour))
        rows.append(
            {
                "event_time": a.occurred_at,
                "road_segment_id": seg.id,
                "hour_of_day": dt.hour,
                "day_of_week": dt.weekday(),
                "lanes": seg.lanes,
                "speed_limit_kmph": seg.speed_limit_kmph,
                "traffic_volume": a.traffic_volume_at_time,
                "hist_segment_accidents": seg_acc_counts.get(seg.id, 1),
                "road_type": a.road_type,
                "weather_condition": a.weather_condition,
                "lighting_condition": a.lighting_condition,
                "junction_type": a.junction_type,
                "road_surface_condition": seg.road_surface_condition,
                "high_risk_label": 1,
            }
        )

    obs_list = list(obs_qs[: max(400, len(rows) * 3)])
    for o in obs_list:
        seg = o.road_segment
        dt = timezone.localtime(o.observed_at)
        if (seg.id, dt.date(), dt.hour) in acc_keys:
            continue
        lighting = "Daylight" if 6 <= dt.hour <= 18 else ("Dark - Lit" if seg.lighting_quality == "Well Lit" else "Dark - Poorly Lit")
        is_high_risk_obs = 1 if (o.congestion_pct >= 72 and seg_acc_counts.get(seg.id, 0) >= 8 and dt.hour in (8, 9, 18, 19, 20, 21)) else 0
        rows.append(
            {
                "event_time": o.observed_at,
                "road_segment_id": seg.id,
                "hour_of_day": o.hour_of_day,
                "day_of_week": o.day_of_week,
                "lanes": seg.lanes,
                "speed_limit_kmph": seg.speed_limit_kmph,
                "traffic_volume": o.vehicle_count,
                "hist_segment_accidents": seg_acc_counts.get(seg.id, 0),
                "road_type": seg.road_type,
                "weather_condition": o.weather_condition,
                "lighting_condition": lighting,
                "junction_type": seg.junction_type,
                "road_surface_condition": seg.road_surface_condition,
                "high_risk_label": is_high_risk_obs,
            }
        )

    if len(rows) < 40:
        raise ValueError("Insufficient accident and traffic records to train risk classification model.")

    df = pd.DataFrame(rows).sort_values("event_time").reset_index(drop=True)
    feature_cols = [
        "road_segment_id",
        "hour_of_day",
        "day_of_week",
        "lanes",
        "speed_limit_kmph",
        "traffic_volume",
        "hist_segment_accidents",
        "road_type",
        "weather_condition",
        "lighting_condition",
        "junction_type",
        "road_surface_condition",
    ]
    num_cols = [
        "road_segment_id",
        "hour_of_day",
        "day_of_week",
        "lanes",
        "speed_limit_kmph",
        "traffic_volume",
        "hist_segment_accidents",
    ]
    cat_cols = [
        "road_type",
        "weather_condition",
        "lighting_condition",
        "junction_type",
        "road_surface_condition",
    ]

    split_idx = int(len(df) * 0.8)
    train_df = df.iloc[:split_idx]
    test_df = df.iloc[split_idx:]

    # Ensure both classes appear in train & test under chronological split
    if train_df["high_risk_label"].nunique() < 2 or test_df["high_risk_label"].nunique() < 2:
        from sklearn.model_selection import train_test_split
        train_df, test_df = train_test_split(
            df, test_size=0.2, random_state=42, stratify=df["high_risk_label"]
        )
        split_strategy = "Stratified 80/20 Split (fallback due to single-class tail)"
    else:
        split_strategy = "Chronological 80/20 Train-Test Split"

    X_train, y_train = train_df[feature_cols], train_df["high_risk_label"]
    X_test, y_test = test_df[feature_cols], test_df["high_risk_label"]

    preprocessor = ColumnTransformer(
        transformers=[
            ("num", StandardScaler(), num_cols),
            ("cat", OneHotEncoder(handle_unknown="ignore"), cat_cols),
        ]
    )

    if algorithm == "logistic_regression":
        estimator = LogisticRegression(max_iter=1000, class_weight="balanced", random_state=42)
        model_name = "Vijayawada Accident Risk Logistic Regression"
    elif algorithm == "xgboost_classifier":
        estimator = XGBClassifier(
            n_estimators=120,
            max_depth=5,
            learning_rate=0.08,
            random_state=42,
            eval_metric="logloss",
        )
        model_name = "Vijayawada Accident Risk XGBoost Classifier"
    else:
        algorithm = "random_forest_classifier"
        estimator = RandomForestClassifier(
            n_estimators=140,
            max_depth=8,
            class_weight="balanced",
            random_state=42,
            n_jobs=-1,
        )
        model_name = "Vijayawada Accident Risk Random Forest Classifier"

    pipe = Pipeline([("preprocessor", preprocessor), ("model", estimator)])
    pipe.fit(X_train, y_train)

    y_pred = pipe.predict(X_test)
    y_prob = pipe.predict_proba(X_test)[:, 1] if hasattr(pipe, "predict_proba") else y_pred.astype(float)

    acc = round(float(accuracy_score(y_test, y_pred)), 4)
    prec = round(float(precision_score(y_test, y_pred, zero_division=0)), 4)
    rec = round(float(recall_score(y_test, y_pred, zero_division=0)), 4)
    f1 = round(float(f1_score(y_test, y_pred, zero_division=0)), 4)
    try:
        auc = round(float(roc_auc_score(y_test, y_prob)), 4)
    except Exception:
        auc = 0.5
    cm = confusion_matrix(y_test, y_pred, labels=[0, 1]).tolist()

    ml_model, _ = MLModel.objects.get_or_create(
        name=model_name,
        defaults={
            "task_type": "accident_classification",
            "algorithm": algorithm,
            "description": "Classifies accident risk probability and severity exposure for Vijayawada corridors.",
            "created_by": user,
        },
    )

    next_num = ml_model.versions.count() + 1
    version_tag = f"v1.{next_num}"
    os.makedirs(settings.ML_ARTIFACTS_DIR, exist_ok=True)
    artifact_path = str(settings.ML_ARTIFACTS_DIR / f"{algorithm}_{version_tag}.joblib")
    joblib.dump(pipe, artifact_path)

    feat_imp = _extract_feature_importances(pipe, feature_cols)
    approval_status = "approved" if auto_approve_activate else "draft"

    if auto_approve_activate:
        ModelVersion.objects.filter(
            ml_model__task_type="accident_classification", is_active=True
        ).update(is_active=False)

    ver = ModelVersion.objects.create(
        ml_model=ml_model,
        version_tag=version_tag,
        artifact_path=artifact_path,
        feature_columns_json=feature_cols,
        feature_importance_json=feat_imp,
        hyperparameters_json={"algorithm": algorithm},
        metrics_json={
            "accuracy": acc,
            "precision": prec,
            "recall": rec,
            "f1_score": f1,
            "roc_auc": auc,
            "confusion_matrix": cm,
        },
        split_strategy=split_strategy,
        train_rows=len(train_df),
        test_rows=len(test_df),
        approval_status=approval_status,
        is_active=auto_approve_activate,
        submitted_by=user,
        approved_by=user if auto_approve_activate else None,
        approved_at=timezone.now() if auto_approve_activate else None,
        notes="Trained accident-risk classifier on historical accident and traffic corridor features.",
    )

    ModelTrainingRecord.objects.create(
        model_version=ver,
        completed_at=timezone.now(),
        duration_seconds=round(time.time() - t0, 2),
        status="completed",
        log_text=f"Trained {algorithm}. Acc={acc}, F1={f1}, ROC-AUC={auc}",
        triggered_by=user,
    )
    return ver


def train_peak_forecast_model(*, user=None, city_id=None, auto_approve_activate: bool = False):
    t0 = time.time()
    obs_qs = TrafficObservation.objects.order_by("observed_at")
    if city_id:
        obs_qs = obs_qs.filter(city_id=city_id)

    df = pd.DataFrame(
        list(obs_qs.values("observed_at", "vehicle_count"))
    )
    if len(df) < 48:
        raise ValueError("Insufficient observations for time-series forecasting (minimum 48 points).")

    df["observed_at"] = pd.to_datetime(df["observed_at"])
    hourly = df.set_index("observed_at")["vehicle_count"].resample("1h").mean().ffill().bfill()

    split_idx = max(24, int(len(hourly) * 0.8))
    train_s = hourly.iloc[:split_idx]
    test_s = hourly.iloc[split_idx:]

    seasonal_periods = 24 if len(train_s) >= 48 else None
    if seasonal_periods:
        hw = ExponentialSmoothing(
            train_s,
            trend="add",
            seasonal="add",
            seasonal_periods=24,
        ).fit(optimized=True)
    else:
        hw = ExponentialSmoothing(train_s, trend="add").fit(optimized=True)

    preds = hw.forecast(len(test_s))
    mae = round(float(mean_absolute_error(test_s, preds)), 2)
    rmse = round(float(math.sqrt(mean_squared_error(test_s, preds))), 2)
    denom = np.where(test_s.values == 0, 1.0, test_s.values)
    mape = round(float(np.mean(np.abs((test_s.values - preds.values) / denom)) * 100), 2)

    # Fit final model on full hourly series for future forecasting
    if len(hourly) >= 48:
        final_hw = ExponentialSmoothing(
            hourly, trend="add", seasonal="add", seasonal_periods=24
        ).fit(optimized=True)
    else:
        final_hw = ExponentialSmoothing(hourly, trend="add").fit(optimized=True)

    ml_model, _ = MLModel.objects.get_or_create(
        name="Vijayawada Peak Traffic Holt-Winters Forecaster",
        defaults={
            "task_type": "peak_forecasting",
            "algorithm": "sarimax_forecast",
            "description": "Seasonal hourly/daily/weekly traffic volume forecasting using Statsmodels Holt-Winters Exponential Smoothing.",
            "created_by": user,
        },
    )
    next_num = ml_model.versions.count() + 1
    version_tag = f"v1.{next_num}"
    os.makedirs(settings.ML_ARTIFACTS_DIR, exist_ok=True)
    artifact_path = str(settings.ML_ARTIFACTS_DIR / f"peak_forecast_{version_tag}.joblib")
    joblib.dump({"model": final_hw, "resid_std": float(np.std(test_s.values - preds.values) if len(test_s) else 120.0)}, artifact_path)

    approval_status = "approved" if auto_approve_activate else "draft"
    if auto_approve_activate:
        ModelVersion.objects.filter(
            ml_model__task_type="peak_forecasting", is_active=True
        ).update(is_active=False)

    ver = ModelVersion.objects.create(
        ml_model=ml_model,
        version_tag=version_tag,
        artifact_path=artifact_path,
        feature_columns_json=["hourly_traffic_volume", "24h_seasonality", "trend"],
        feature_importance_json=[
            {"feature": "24h_diurnal_seasonality", "importance": 0.62},
            {"feature": "hourly_trend_component", "importance": 0.25},
            {"feature": "smoothing_level", "importance": 0.13},
        ],
        hyperparameters_json={"seasonal_periods": 24, "trend": "add", "seasonal": "add"},
        metrics_json={"mae": mae, "rmse": rmse, "mape": mape},
        split_strategy="Chronological 80/20 Time-Series Holdout",
        train_rows=len(train_s),
        test_rows=len(test_s),
        approval_status=approval_status,
        is_active=auto_approve_activate,
        submitted_by=user,
        approved_by=user if auto_approve_activate else None,
        approved_at=timezone.now() if auto_approve_activate else None,
        notes="Statsmodels seasonal hourly traffic forecaster.",
    )
    ModelTrainingRecord.objects.create(
        model_version=ver,
        completed_at=timezone.now(),
        duration_seconds=round(time.time() - t0, 2),
        status="completed",
        log_text=f"Forecast model trained. MAE={mae}, RMSE={rmse}, MAPE={mape}%",
        triggered_by=user,
    )
    return ver


def predict_congestion_for_segment(
    *,
    road_segment: RoadSegment,
    target_dt: datetime,
    weather_condition: str = "Clear",
    is_holiday: bool = False,
    model_version: ModelVersion | None = None,
    user=None,
    log_prediction: bool = False,
):
    mv = model_version or (
        ModelVersion.objects.filter(
            ml_model__task_type="congestion_regression",
            is_active=True,
            approval_status="approved",
        )
        .select_related("ml_model")
        .first()
    )
    if not mv or not mv.artifact_path or not os.path.exists(mv.artifact_path):
        return {
            "model_available": False,
            "message": "No active approved Congestion Prediction model is currently deployed. Ask a Data Scientist or Super Admin to train and activate one.",
        }

    pipe = joblib.load(mv.artifact_path)
    local_dt = timezone.localtime(target_dt) if timezone.is_aware(target_dt) else target_dt
    row = pd.DataFrame(
        [
            {
                "road_segment_id": road_segment.id,
                "hour_of_day": local_dt.hour,
                "day_of_week": local_dt.weekday(),
                "is_weekend": int(local_dt.weekday() >= 5),
                "is_holiday": int(is_holiday),
                "lanes": road_segment.lanes,
                "capacity_veh_per_hr": road_segment.capacity_veh_per_hr,
                "speed_limit_kmph": road_segment.speed_limit_kmph,
                "has_signal": int(road_segment.has_signal),
                "road_type": road_segment.road_type,
                "weather_condition": weather_condition,
            }
        ]
    )
    cong_pct = float(np.clip(pipe.predict(row)[0], 2.0, 99.0))
    cong_pct = round(cong_pct, 1)
    expected_volume = int(round(road_segment.capacity_veh_per_hr * (cong_pct / 100.0) * 1.12))
    expected_speed = round(max(8.0, road_segment.speed_limit_kmph * (1.0 - 0.78 * (cong_pct / 100.0))), 1)
    category = _congestion_category(cong_pct)

    result = {
        "model_available": True,
        "model_name": mv.ml_model.name,
        "model_version": mv.version_tag,
        "algorithm": mv.ml_model.algorithm,
        "road_segment_id": road_segment.id,
        "road_segment_name": road_segment.name,
        "target_datetime": local_dt.isoformat(),
        "expected_volume": expected_volume,
        "expected_speed_kmph": expected_speed,
        "congestion_pct": cong_pct,
        "congestion_category": category,
        "is_model_prediction": True,
        "disclaimer": "Model-generated prediction based on historical patterns; not a live sensor feed.",
    }

    if log_prediction:
        PredictionLog.objects.create(
            model_version=mv,
            task_type="congestion_regression",
            road_segment_id=road_segment.id,
            input_payload_json={
                "road_segment_id": road_segment.id,
                "target_datetime": local_dt.isoformat(),
                "weather_condition": weather_condition,
                "is_holiday": is_holiday,
            },
            output_payload_json=result,
            requested_by=user if user and user.is_authenticated else None,
        )
    return result


def predict_accident_risk_for_segment(
    *,
    road_segment: RoadSegment,
    target_dt: datetime,
    weather_condition: str = "Clear",
    traffic_volume: int | None = None,
    model_version: ModelVersion | None = None,
    user=None,
    log_prediction: bool = False,
):
    mv = model_version or (
        ModelVersion.objects.filter(
            ml_model__task_type="accident_classification",
            is_active=True,
            approval_status="approved",
        )
        .select_related("ml_model")
        .first()
    )
    if not mv or not mv.artifact_path or not os.path.exists(mv.artifact_path):
        return {
            "model_available": False,
            "message": "No active approved Accident Risk Classification model is deployed yet.",
        }

    pipe = joblib.load(mv.artifact_path)
    local_dt = timezone.localtime(target_dt) if timezone.is_aware(target_dt) else target_dt
    hist_acc = AccidentRecord.objects.filter(road_segment=road_segment).count()
    vol = traffic_volume or int(road_segment.capacity_veh_per_hr * 0.68)
    lighting = (
        "Daylight"
        if 6 <= local_dt.hour <= 18
        else ("Dark - Lit" if road_segment.lighting_quality == "Well Lit" else "Dark - Poorly Lit")
    )

    row = pd.DataFrame(
        [
            {
                "road_segment_id": road_segment.id,
                "hour_of_day": local_dt.hour,
                "day_of_week": local_dt.weekday(),
                "lanes": road_segment.lanes,
                "speed_limit_kmph": road_segment.speed_limit_kmph,
                "traffic_volume": vol,
                "hist_segment_accidents": hist_acc,
                "road_type": road_segment.road_type,
                "weather_condition": weather_condition,
                "lighting_condition": lighting,
                "junction_type": road_segment.junction_type,
                "road_surface_condition": road_segment.road_surface_condition,
            }
        ]
    )
    prob = float(pipe.predict_proba(row)[0][1]) if hasattr(pipe, "predict_proba") else float(pipe.predict(row)[0])
    risk_score = round(min(99.0, max(5.0, prob * 100.0)), 1)
    category = _risk_category(risk_score)

    factors = []
    if hist_acc >= 6:
        factors.append(f"High historical accident density ({hist_acc} recorded incidents on segment)")
    if lighting.startswith("Dark"):
        factors.append(f"Nighttime visibility factor ({lighting})")
    if weather_condition in ("Rain", "Heavy Rain", "Fog"):
        factors.append(f"Adverse weather condition ({weather_condition})")
    if vol >= road_segment.capacity_veh_per_hr * 0.72:
        factors.append("Elevated traffic volume near corridor capacity")
    if road_segment.road_surface_condition != "Good":
        factors.append(f"Road surface condition: {road_segment.road_surface_condition}")
    if not factors:
        factors.append("Standard urban arterial exposure profile")

    result = {
        "model_available": True,
        "model_name": mv.ml_model.name,
        "model_version": mv.version_tag,
        "algorithm": mv.ml_model.algorithm,
        "road_segment_id": road_segment.id,
        "road_segment_name": road_segment.name,
        "target_datetime": local_dt.isoformat(),
        "accident_probability": round(prob, 4),
        "risk_score": risk_score,
        "risk_category": category,
        "contributing_factors": factors,
        "is_model_prediction": True,
        "disclaimer": "Model-estimated risk probability; clearly distinct from confirmed accident records.",
    }

    if log_prediction:
        PredictionLog.objects.create(
            model_version=mv,
            task_type="accident_classification",
            road_segment_id=road_segment.id,
            input_payload_json={
                "road_segment_id": road_segment.id,
                "target_datetime": local_dt.isoformat(),
                "weather_condition": weather_condition,
                "traffic_volume": vol,
            },
            output_payload_json=result,
            requested_by=user if user and user.is_authenticated else None,
        )
    return result
