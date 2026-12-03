# ML Feature Dictionary

## Congestion Regression (`RandomForestRegressor`, `XGBRegressor`)
- `road_segment_id`, `hour_of_day`, `day_of_week`, `is_weekend`, `is_holiday`
- `lanes`, `capacity_veh_per_hr`, `speed_limit_kmph`, `has_signal`
- `road_type`, `weather_condition`

## Accident Risk Classification (`LogisticRegression`, `RandomForestClassifier`, `XGBClassifier`)
- Includes historical segment accident density, lighting condition (`Daylight`, `Dark - Lit`, `Dark - Poorly Lit`), junction type, and surface condition.
