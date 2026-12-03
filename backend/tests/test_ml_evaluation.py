"""Unit tests for regression, classification, forecast evaluation, and TimeSeriesSplit CV."""
from django.test import SimpleTestCase
from apps.ml_models.regression_eval import evaluate_regression_predictions
from apps.ml_models.classification_eval import evaluate_risk_classifier
from apps.ml_models.forecast_eval import evaluate_forecast_series
from apps.ml_models.cv_runner import get_timeseries_cv_folds, summarize_cv_scores


class MLEvaluationUnitTests(SimpleTestCase):
    def test_metrics_and_cv(self):
        reg = evaluate_regression_predictions([10, 20, 30], [11, 19, 31])
        self.assertLess(reg["mae"], 2.0)
        clf = evaluate_risk_classifier([0, 1, 0, 1], [0, 1, 0, 1], [0.1, 0.9, 0.2, 0.8])
        self.assertEqual(clf["accuracy"], 1.0)
        fc = evaluate_forecast_series([100, 200], [110, 190])
        self.assertGreater(fc["mape"], 0.0)
        folds = get_timeseries_cv_folds(50, 3)
        self.assertEqual(len(folds), 3)
        self.assertEqual(summarize_cv_scores([0.8, 0.9])["mean"], 0.85)
