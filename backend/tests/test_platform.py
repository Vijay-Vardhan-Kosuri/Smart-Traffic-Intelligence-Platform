import io
import os
from django.core.management import call_command
from rest_framework.test import APIClient, APITestCase


class SmartTrafficPlatformIntegrationTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_platform")

    def _auth_client(self, username: str, password: str) -> APIClient:
        client = APIClient()
        res = client.post(
            "/api/v1/auth/login/",
            {"username": username, "password": password},
            format="json",
        )
        self.assertEqual(res.status_code, 200, res.content)
        client.credentials(HTTP_AUTHORIZATION=f"Bearer {res.data['access']}")
        return client

    def test_public_registration_and_rbac_enforcement(self):
        anon = APIClient()
        reg = anon.post(
            "/api/v1/auth/register/",
            {
                "username": "test_citizen_01",
                "email": "testcitizen01@example.com",
                "full_name": "Test Citizen",
                "phone": "9876543210",
                "password": "StrongPassword@123",
                "confirm_password": "StrongPassword@123",
            },
            format="json",
        )
        self.assertEqual(reg.status_code, 201)
        self.assertEqual(reg.data["user"]["role_slug"], "public_user")

        citizen = self._auth_client("citizen_user", "Citizen@2026!")
        self.assertEqual(citizen.get("/api/v1/auth/users/").status_code, 403)
        self.assertEqual(citizen.get("/api/v1/datasets/").status_code, 403)
        self.assertEqual(citizen.get("/api/v1/ml/models/").status_code, 403)
        self.assertEqual(citizen.get("/api/v1/audit/logs/").status_code, 403)
        self.assertEqual(
            citizen.post(
                "/api/v1/reports/",
                {"report_type": "city_traffic_summary", "file_format": "csv"},
                format="json",
            ).status_code,
            403,
        )

        self.assertEqual(citizen.get("/api/v1/traffic/search/?q=Benz%20Circle").status_code, 200)
        self.assertEqual(citizen.get("/api/v1/predictions/peak-forecast/").status_code, 200)

        acc_res = citizen.get("/api/v1/accidents/records/")
        self.assertEqual(acc_res.status_code, 200)
        first_acc = acc_res.data["results"][0]
        self.assertNotIn("casualties", first_acc)
        self.assertNotIn("contributing_factor", first_acc)

    def test_data_scientist_vs_super_admin_ml_governance(self):
        ds = self._auth_client("data_scientist", "Science@2026!")
        train_res = ds.post(
            "/api/v1/ml/train/",
            {"task_type": "congestion_regression", "algorithm": "random_forest_regressor"},
            format="json",
        )
        self.assertEqual(train_res.status_code, 201)
        ver_id = train_res.data["id"]
        self.assertFalse(train_res.data["is_active"])

        sub_res = ds.post(f"/api/v1/ml/versions/{ver_id}/submit/", {}, format="json")
        self.assertEqual(sub_res.status_code, 200)
        self.assertEqual(sub_res.data["approval_status"], "submitted")

        deny_res = ds.post(f"/api/v1/ml/versions/{ver_id}/approve_activate/", {}, format="json")
        self.assertEqual(deny_res.status_code, 403)

        sa = self._auth_client("superadmin", "Admin@2026!")
        app_res = sa.post(f"/api/v1/ml/versions/{ver_id}/approve_activate/", {}, format="json")
        self.assertEqual(app_res.status_code, 200)
        self.assertTrue(app_res.data["is_active"])
        self.assertEqual(app_res.data["approval_status"], "approved")

    def test_predictions_search_routing_and_hotspots(self):
        analyst = self._auth_client("safety_analyst", "Safety@2026!")
        acc_res = analyst.get("/api/v1/accidents/records/")
        self.assertEqual(acc_res.status_code, 200)
        self.assertIn("contributing_factor", acc_res.data["results"][0])

        clust_res = analyst.post(
            "/api/v1/accidents/hotspots/run_clustering/",
            {"algorithm": "DBSCAN", "eps_km": 0.55, "min_samples": 3},
            format="json",
        )
        self.assertEqual(clust_res.status_code, 200)
        self.assertGreaterEqual(clust_res.data["cluster_count"], 1)

        search_res = analyst.get("/api/v1/traffic/search/?q=16.4971,80.6562")
        self.assertEqual(search_res.status_code, 200)
        self.assertTrue(search_res.data["found"])
        self.assertTrue(search_res.data["congestion_prediction"]["model_available"])

        ctrl = self._auth_client("traffic_admin", "Traffic@2026!")
        segs = ctrl.get("/api/v1/geo/segments/").data
        locs = ctrl.get("/api/v1/geo/locations/").data
        seg_id = segs[0]["id"]

        pred_res = ctrl.post(
            "/api/v1/predictions/congestion/",
            {"road_segment_id": seg_id, "weather_condition": "Rain", "is_holiday": False},
            format="json",
        )
        self.assertEqual(pred_res.status_code, 200)
        self.assertIn(pred_res.data["congestion_category"], ("Low", "Moderate", "High", "Severe"))

        risk_res = analyst.post(
            "/api/v1/predictions/accident-risk/",
            {"road_segment_id": seg_id, "weather_condition": "Rain"},
            format="json",
        )
        self.assertEqual(risk_res.status_code, 200)
        self.assertIn(risk_res.data["risk_category"], ("Low", "Moderate", "High", "Critical"))

        route_res = ctrl.post(
            "/api/v1/routing/recommend/",
            {"origin_id": locs[0]["id"], "destination_id": locs[3]["id"], "criteria": "balanced"},
            format="json",
        )
        self.assertEqual(route_res.status_code, 200)
        self.assertGreater(route_res.data["primary_route"]["distance_km"], 0)

    def test_incident_workflow_datasets_and_reports(self):
        ctrl = self._auth_client("traffic_admin", "Traffic@2026!")
        officer = self._auth_client("ops_officer", "Officer@2026!")
        sa = self._auth_client("superadmin", "Admin@2026!")

        inc = officer.post(
            "/api/v1/alerts/incidents/",
            {"title": "Test bottleneck at MG Road", "description": "Lane blocked", "priority": "high"},
            format="json",
        )
        self.assertEqual(inc.status_code, 201)
        inc_id = inc.data["id"]
        upd = officer.post(
            f"/api/v1/alerts/incidents/{inc_id}/update_status/",
            {"status": "in_progress", "operational_notes": "Cone diversion placed"},
            format="json",
        )
        self.assertEqual(upd.status_code, 200)
        self.assertEqual(upd.data["status"], "in_progress")

        ds_client = self._auth_client("data_scientist", "Science@2026!")
        csv_bytes = io.BytesIO(
            b"observed_at,vehicle_count,avg_speed_kmph\n2026-11-01 09:00:00,1800,32.5\n2026-11-01 09:00:00,1800,32.5\n2026-11-01 10:00:00,,36.0\n"
        )
        csv_bytes.name = "sample_traffic.csv"
        up_res = ds_client.post(
            "/api/v1/datasets/upload/",
            {"file": csv_bytes, "name": "Django Test Sample Traffic", "dataset_type": "historical_traffic"},
            format="multipart",
        )
        self.assertEqual(up_res.status_code, 201)
        ds_id = up_res.data["id"]
        self.assertEqual(up_res.data["latest_version"]["duplicate_rows_count"], 1)
        self.assertEqual(up_res.data["latest_version"]["missing_values_count"], 1)

        clean_res = ds_client.post(
            f"/api/v1/datasets/{ds_id}/clean/",
            {"drop_duplicates": True, "fill_missing": "median_mode", "extract_time_features": True},
            format="json",
        )
        self.assertEqual(clean_res.status_code, 200)
        self.assertEqual(clean_res.data["duplicate_rows_count"], 0)
        self.assertEqual(clean_res.data["missing_values_count"], 0)

        for fmt in ("pdf", "csv", "xlsx"):
            rep = ctrl.post(
                "/api/v1/reports/",
                {"report_type": "city_traffic_summary", "file_format": fmt},
                format="json",
            )
            self.assertEqual(rep.status_code, 201)
            self.assertTrue(os.path.exists(rep.data["file_path"]))
            dl = ctrl.get(f"/api/v1/reports/{rep.data['id']}/download/")
            self.assertEqual(dl.status_code, 200)

        self.assertEqual(sa.get("/api/v1/audit/logs/").status_code, 200)
        self.assertEqual(sa.get("/api/v1/audit/health/").status_code, 200)
