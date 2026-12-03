# Smart Traffic & Accident Intelligence Platform

A full-stack Data Science, Geospatial Intelligence, Machine Learning, and Role-Based Access Control (RBAC) platform focused on **Vijayawada, Andhra Pradesh, India**, with an extensible architecture for cities across Andhra Pradesh and India.

---

## 1. Architecture & Technology Stack

- **Frontend**: React 18, TypeScript, Vite, Tailwind CSS, React Router, Axios, Lucide React, Recharts, Leaflet & React-Leaflet (OpenStreetMap), React Hook Form.
- **Backend**: Python, Django, Django REST Framework, SimpleJWT (access + refresh + token blacklisting), Django Filter, CORS Headers, Celery + Redis.
- **Database**: MySQL 8.0 (`DB_ENGINE=mysql` via PyMySQL) with SQLite fallback (`DB_ENGINE=sqlite`) for isolated development/testing.
- **Data Science & ML**: Pandas, NumPy, Scikit-learn, XGBoost, Statsmodels (Holt-Winters Seasonal Forecasting), Joblib, Matplotlib, Seaborn, GeoPandas, Shapely, Folium.
- **Reporting**: ReportLab (PDF), OpenPyXL (Excel `.xlsx`), CSV.

---

## 2. Role-Based Access Control (RBAC)

Permissions are enforced on the **backend API** via `apps/core/permissions.py` (`HasPlatformPermission`, `IsSuperAdmin`) and synced with Django Groups & granular module/action permissions (`apps/accounts/rbac_seed.py`).

| Role | Slug | Key Capabilities | Restrictions | Demo Login |
| :--- | :--- | :--- | :--- | :--- |
| **Super Admin** | `super_admin` | Unrestricted platform governance, user/role/permission CRUD, city config, dataset management, ML approval/activation, audit logs, system health | None | `superadmin` / `Admin@2026!` |
| **Traffic Control Administrator** | `traffic_control_admin` | City traffic analytics, congestion predictions, peak forecasting, alert monitoring, route recommendations, incident assignment, traffic reports | Cannot manage Super Admin, platform settings, or ML governance | `traffic_admin` / `Traffic@2026!` |
| **Traffic Operations Officer** | `traffic_operations_officer` | Operational dashboard, zone alerts, incident status updates (`reported` -> `acknowledged` -> `in_progress` -> `resolved`), operational notes, routes | Cannot manage users/roles, train ML models, or modify datasets | `ops_officer` / `Officer@2026!` |
| **Road Safety & Accident Analyst** | `road_safety_analyst` | Detailed accident records, DBSCAN/K-Means hotspot detection, risk classification, road safety reports | Cannot manage users, system settings, or deploy ML models | `safety_analyst` / `Safety@2026!` |
| **Data Scientist / ML Engineer** | `data_scientist` | Upload/clean/transform datasets, feature engineering, train & compare ML models, view feature importance, submit models for approval | Cannot assign Super Admin privileges or activate production models without Super Admin approval | `data_scientist` / `Science@2026!` |
| **Public User / Citizen** | `public_user` | Corridor intelligence search, public congestion & hotspot visibility, peak hours, alternative routes, public incident reporting | Cannot access sensitive accident fields, datasets, ML lab, reports, or admin panels | `citizen_user` / `Citizen@2026!` |

---

## 3. Data Provenance & Transparency

Every geospatial segment, traffic observation, accident record, and ML prediction tracks explicit provenance (`REAL_VERIFIED`, `PUBLIC_HISTORICAL`, `SYNTHETIC_DEMO`, `MODEL_PREDICTED`):
- **Road Geometry**: OpenStreetMap Vijayawada corridor coordinates (`PUBLIC_HISTORICAL`).
- **Initial Traffic & Accident Records**: Clearly labeled **Calibrated Demonstration Datasets (`SYNTHETIC_DEMO`)** modeled on Vijayawada's real arterial hubs (Benz Circle, MG Road, Eluru Road, Bandar Road, Kanuru, Ramavarappadu Ring, Auto Nagar, Bhavanipuram, Vijayawada Railway Station, PNBS, Prakasam Barrage).
- **Predictions & Routing**: Model outputs are explicitly badged as `Model Prediction`, and route travel times explicitly state they are model/historical estimates rather than live GPS feeds.

---

## 4. Setup & Startup Instructions

### A. Database Setup (MySQL 8.0)
1. Create the MySQL database and user:
   ```sql
   CREATE DATABASE smart_traffic_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
   CREATE USER 'traffic_admin'@'localhost' IDENTIFIED BY 'YourStrongPassword';
   GRANT ALL PRIVILEGES ON smart_traffic_db.* TO 'traffic_admin'@'localhost';
   FLUSH PRIVILEGES;
   ```
2. Copy `.env.example` to `backend/.env` and configure `DB_ENGINE=mysql` with your MySQL credentials (or set `DB_ENGINE=sqlite` for isolated local testing).

### B. Backend Setup, Seeding & ML Model Training
```bash
cd backend
pip install -r requirements.txt
python manage.py makemigrations
python manage.py migrate
python manage.py seed_platform
python manage.py runserver 0.0.0.0:8000
```
`seed_platform` initializes all 6 RBAC roles and permissions, creates the 6 demo user accounts, populates Vijayawada + Andhra Pradesh expansion cities, generates calibrated demonstration datasets + CSVs, runs DBSCAN & K-Means hotspot clustering, and trains & activates the initial Congestion, Accident Risk, and Peak Forecasting models.

### C. Frontend Setup
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173`.

### D. Running Automated Tests
```bash
cd backend
python manage.py test
```
Or via pytest (`pytest-django`):
```bash
python -m pytest -v
```

---

## 5. API Documentation Overview

Base URL: `/api/v1/`

- **Authentication & RBAC (`/api/v1/auth/`)**:
  - `POST /auth/login/`, `POST /auth/register/`, `POST /auth/logout/`, `POST /auth/token/refresh/`
  - `GET/PATCH /auth/me/`, `POST /auth/forgot-password/`, `POST /auth/reset-password/`
  - `GET/POST/PATCH/DELETE /auth/users/`, `GET/POST /auth/roles/`, `POST /auth/roles/<id>/set_permissions/`, `GET /auth/permissions/`
- **Dashboard & Health**: `GET /health/`, `GET /dashboard/overview/`
- **Traffic & Search**: `GET /traffic/autocomplete/`, `GET /traffic/search/`, `GET /traffic/observations/`
- **Geospatial & Map**: `GET /geo/cities/`, `GET /geo/locations/`, `GET /geo/segments/`, `GET /geo/map-layers/`
- **Accidents & Hotspots**: `GET /accidents/records/`, `GET /accidents/analytics/`, `GET /accidents/hotspots/`, `POST /accidents/hotspots/run_clustering/`
- **Predictions & Forecasting**: `POST /predictions/congestion/`, `POST /predictions/accident-risk/`, `GET /predictions/peak-forecast/`
- **Routing**: `POST /routing/recommend/`
- **Datasets**: `GET /datasets/`, `POST /datasets/upload/`, `GET /datasets/<id>/versions/`, `POST /datasets/<id>/clean/`
- **ML Governance**: `GET /ml/models/`, `GET /ml/versions/`, `POST /ml/train/`, `POST /ml/versions/<id>/submit/`, `POST /ml/versions/<id>/approve_activate/`, `POST /ml/versions/<id>/deactivate/`, `GET /ml/prediction-logs/`
- **Alerts & Incidents**: `GET/POST /alerts/traffic-alerts/`, `POST /alerts/traffic-alerts/<id>/resolve/`, `GET/POST /alerts/incidents/`, `POST /alerts/incidents/<id>/update_status/`, `POST /alerts/incidents/<id>/assign/`
- **Reports**: `GET/POST /reports/`, `GET /reports/<id>/download/`
- **Audit & System**: `GET /audit/logs/`, `GET /audit/health/`, `GET/PATCH /audit/settings/`, `GET/PATCH /audit/api-configs/`
