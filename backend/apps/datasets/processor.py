import os
import json
import pandas as pd
import numpy as np
from django.conf import settings


REQUIRED_COLUMNS_BY_TYPE = {
    "historical_traffic": ["observed_at", "vehicle_count", "avg_speed_kmph"],
    "vehicle_counts": ["observed_at", "vehicle_count"],
    "road_networks": ["code", "name", "length_km"],
    "accident_records": ["occurred_at", "latitude", "longitude", "severity"],
    "weather_observations": ["observed_at", "condition", "temperature_c"],
    "traffic_incidents": ["title", "incident_type", "latitude", "longitude"],
}


def load_dataframe(file_path: str) -> pd.DataFrame:
    ext = os.path.splitext(file_path)[1].lower()
    if ext in (".xlsx", ".xls"):
        return pd.read_excel(file_path)
    return pd.read_csv(file_path)


def analyze_dataframe(df: pd.DataFrame, dataset_type: str) -> dict:
    row_count = int(len(df))
    col_count = int(len(df.columns))
    columns = [str(c) for c in df.columns]
    missing_by_col = {str(col): int(df[col].isna().sum()) for col in df.columns}
    total_missing = int(sum(missing_by_col.values()))
    duplicate_rows = int(df.duplicated().sum())

    expected = REQUIRED_COLUMNS_BY_TYPE.get(dataset_type, [])
    missing_required = [c for c in expected if c not in columns]

    total_cells = max(1, row_count * max(1, col_count))
    completeness = 1.0 - (total_missing / total_cells)
    uniqueness = 1.0 - (duplicate_rows / max(1, row_count))
    schema_penalty = 0.25 if missing_required else 0.0
    quality_score = round(max(0.0, min(100.0, (completeness * 0.65 + uniqueness * 0.35 - schema_penalty) * 100)), 1)

    numeric_stats = {}
    for col in df.select_dtypes(include=[np.number]).columns[:12]:
        series = df[col].dropna()
        if len(series):
            numeric_stats[str(col)] = {
                "mean": round(float(series.mean()), 3),
                "min": round(float(series.min()), 3),
                "max": round(float(series.max()), 3),
                "std": round(float(series.std() or 0.0), 3),
            }

    preview_df = df.head(20).fillna("").astype(str)
    preview_rows = preview_df.to_dict(orient="records")

    validation_status = "failed" if (row_count == 0 or missing_required) else "validated"

    return {
        "row_count": row_count,
        "column_count": col_count,
        "columns": columns,
        "missing_values_count": total_missing,
        "duplicate_rows_count": duplicate_rows,
        "quality_score": quality_score,
        "validation_status": validation_status,
        "quality_report": {
            "missing_by_column": missing_by_col,
            "missing_required_columns": missing_required,
            "expected_columns": expected,
            "duplicate_rows": duplicate_rows,
            "numeric_summary": numeric_stats,
            "dtypes": {str(c): str(df[c].dtype) for c in df.columns},
            "preview_rows": preview_rows,
        },
    }


def clean_and_transform_dataframe(
    file_path: str,
    output_path: str,
    drop_duplicates: bool = True,
    fill_missing: str = "median_mode",
    selected_features: list | None = None,
    extract_time_features: bool = True,
):
    df = load_dataframe(file_path)
    actions = []

    if selected_features:
        valid_cols = [c for c in selected_features if c in df.columns]
        if valid_cols:
            df = df[valid_cols].copy()
            actions.append(f"Selected {len(valid_cols)} features: {', '.join(valid_cols)}")

    if drop_duplicates:
        before = len(df)
        df = df.drop_duplicates().copy()
        removed = before - len(df)
        actions.append(f"Removed {removed} duplicate rows.")

    if fill_missing == "drop_rows":
        before = len(df)
        df = df.dropna().copy()
        actions.append(f"Dropped {before - len(df)} rows containing missing values.")
    elif fill_missing == "median_mode":
        filled_cols = 0
        for col in df.columns:
            if df[col].isna().any():
                if pd.api.types.is_numeric_dtype(df[col]):
                    df[col] = df[col].fillna(df[col].median())
                else:
                    mode_vals = df[col].mode()
                    df[col] = df[col].fillna(mode_vals.iloc[0] if len(mode_vals) else "Unknown")
                filled_cols += 1
        actions.append(f"Imputed missing values across {filled_cols} columns (median/mode).")

    if extract_time_features:
        for time_col in ("observed_at", "occurred_at"):
            if time_col in df.columns:
                parsed = pd.to_datetime(df[time_col], errors="coerce")
                if parsed.notna().sum() > 0:
                    df["hour_of_day"] = parsed.dt.hour.fillna(0).astype(int)
                    df["day_of_week"] = parsed.dt.dayofweek.fillna(0).astype(int)
                    df["is_weekend"] = (df["day_of_week"] >= 5).astype(int)
                    actions.append(f"Extracted temporal features (hour_of_day, day_of_week, is_weekend) from '{time_col}'.")
                break

    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    df.to_csv(output_path, index=False)
    return df, actions
