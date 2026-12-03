"""Recommended hyperparameter presets for congestion and accident-risk estimators."""

MODEL_HYPERPARAM_DEFAULTS = {
    "random_forest_regressor": {"n_estimators": 120, "max_depth": 8, "min_samples_leaf": 2},
    "xgboost_regressor": {"n_estimators": 120, "max_depth": 6, "learning_rate": 0.08, "subsample": 0.9},
    "random_forest_classifier": {"n_estimators": 140, "max_depth": 8, "class_weight": "balanced"},
    "xgboost_classifier": {"n_estimators": 120, "max_depth": 5, "learning_rate": 0.08},
    "logistic_regression": {"max_iter": 1000, "class_weight": "balanced"},
}
