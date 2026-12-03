import os
import random
from datetime import timedelta
import pandas as pd
from django.conf import settings
from django.core.management.base import BaseCommand
from django.utils import timezone

from apps.accounts.models import User, Role, UserRoleAssignment, UserNotification
from apps.accounts.rbac_seed import sync_rbac_roles_and_permissions
from apps.audit.models import SystemSetting, APIConfiguration
from apps.audit.services import log_audit_event
from apps.geospatial.models import City, Location, RoadSegment, WeatherObservation
from apps.traffic.models import TrafficObservation
from apps.accidents.models import AccidentRecord
from apps.accidents.clustering import detect_accident_hotspots
from apps.datasets.models import Dataset, DatasetVersion
from apps.datasets.processor import analyze_dataframe
from apps.alerts.models import TrafficAlert, Incident, IncidentAssignment
from apps.ml_models.pipeline import (
    train_congestion_model,
    train_accident_risk_model,
    train_peak_forecast_model,
)


class Command(BaseCommand):
    help = "Seeds Vijayawada Smart Traffic & Accident Intelligence Platform with RBAC, OSM corridors, demo datasets, and trained ML models."

    def handle(self, *args, **options):
        rng = random.Random(2026)
        self.stdout.write("1. Syncing RBAC roles and permissions...")
        sync_rbac_roles_and_permissions()

        demo_users = [
            ("superadmin", "superadmin@vijayawadatraffic.in", "Arjun Rao (Super Admin)", "super_admin", "Platform Engineering", "All Zones", "Admin@2026!"),
            ("traffic_admin", "control.admin@vijayawadatraffic.in", "Lakshmi Narayana (Traffic Control)", "traffic_control_admin", "Vijayawada Traffic Control", "Central & East", "Traffic@2026!"),
            ("ops_officer", "officer.kiran@vijayawadatraffic.in", "Kiran Kumar (Operations Officer)", "traffic_operations_officer", "Field Operations", "Benz Circle & MG Road", "Officer@2026!"),
            ("safety_analyst", "analyst.meena@vijayawadatraffic.in", "Dr. Meena Devi (Safety Analyst)", "road_safety_analyst", "Road Safety Cell", "All Zones", "Safety@2026!"),
            ("data_scientist", "ml.rohit@vijayawadatraffic.in", "Rohit Varma (ML Engineer)", "data_scientist", "Data Science Lab", "All Zones", "Science@2026!"),
            ("citizen_user", "citizen.sita@example.in", "Sita Mahalakshmi (Citizen)", "public_user", "Public", "Kanuru", "Citizen@2026!"),
        ]

        created_users = {}
        for username, email, full_name, role_slug, dept, zone, pwd in demo_users:
            role = Role.objects.get(slug=role_slug)
            user, created = User.objects.get_or_create(
                username=username,
                defaults={
                    "email": email,
                    "full_name": full_name,
                    "role": role,
                    "department": dept,
                    "assigned_zone": zone,
                    "is_active": True,
                    "is_superuser": role_slug == "super_admin",
                    "is_staff": role_slug == "super_admin",
                },
            )
            if created:
                user.set_password(pwd)
                user.save()
                UserRoleAssignment.objects.create(
                    user=user, role=role, notes="Initial platform seed"
                )
            created_users[role_slug] = user

        super_admin = created_users["super_admin"]

        self.stdout.write("2. Seeding Cities (Vijayawada primary + AP expansion cities)...")
        vja, _ = City.objects.get_or_create(
            name="Vijayawada",
            defaults={
                "state": "Andhra Pradesh",
                "country": "India",
                "center_lat": 16.5062,
                "center_lng": 80.6480,
                "default_zoom": 13,
                "population_est": 1495000,
                "is_primary": True,
                "is_active": True,
                "boundary_geojson": {
                    "type": "Polygon",
                    "coordinates": [[[80.575, 16.475], [80.720, 16.475], [80.720, 16.555], [80.575, 16.555], [80.575, 16.475]]],
                },
            },
        )
        for cname, lat, lng, pop in [
            ("Visakhapatnam", 17.6868, 83.2185, 2280000),
            ("Guntur", 16.3067, 80.4365, 920000),
            ("Tirupati", 13.6288, 79.4192, 510000),
        ]:
            City.objects.get_or_create(
                name=cname,
                defaults={
                    "state": "Andhra Pradesh",
                    "country": "India",
                    "center_lat": lat,
                    "center_lng": lng,
                    "default_zoom": 12,
                    "population_est": pop,
                    "is_primary": False,
                    "is_active": True,
                },
            )

        self.stdout.write("3. Seeding Vijayawada OpenStreetMap locations & road segments...")
        loc_specs = [
            ("Benz Circle", "Junction", 16.4971, 80.6562, "Central Zone", True, "Major NH-16 / MG Road / Bandar Road arterial intersection."),
            ("MG Road", "Corridor", 16.5044, 80.6425, "Central Zone", True, "Primary commercial arterial linking Benz Circle to Police Control Room."),
            ("Eluru Road", "Corridor", 16.5126, 80.6295, "Central Zone", True, "High-density commercial corridor connecting Governorpet & Ramavarappadu."),
            ("Bandar Road", "Corridor", 16.4945, 80.6598, "South-East Zone", True, "Key arterial heading southeast from Benz Circle through Patamata."),
            ("Kanuru", "Locality", 16.5024, 80.6889, "East Zone", True, "Rapidly growing eastern residential & educational corridor."),
            ("Ramavarappadu Ring", "Junction", 16.5245, 80.6708, "North-East Zone", True, "Major NH-16 & Inner Ring Road rotary junction."),
            ("Auto Nagar", "Locality", 16.4998, 80.6742, "East Zone", True, "Major industrial & heavy-vehicle logistics hub."),
            ("Bhavanipuram", "Locality", 16.5228, 80.5948, "West Zone", True, "Western residential & NH-65 gateway corridor."),
            ("Vijayawada Railway Station", "Transit Hub", 16.5187, 80.6199, "West-Central Zone", True, "Major South Central Railway junction with heavy passenger & auto flow."),
            ("Pandit Nehru Bus Station", "Transit Hub", 16.5094, 80.6164, "West-Central Zone", True, "APSRTC central bus terminal near Krishna River."),
            ("Prakasam Barrage", "Bridge", 16.5065, 80.6050, "West Zone", False, "Primary river crossing connecting Vijayawada and Tadepalli/Guntur."),
            ("Patamata", "Locality", 16.4932, 80.6661, "South-East Zone", False, "Dense commercial & residential hub along Bandar Road."),
            ("Gunadala", "Locality", 16.5262, 80.6468, "North Zone", False, "Northern residential & Eluru Road connector."),
            ("Gollapudi", "Locality", 16.5405, 80.5912, "North-West Zone", False, "NH-65 freight & suburban market corridor."),
        ]

        loc_objs = {}
        for name, ltype, lat, lng, zone, pop_search, desc in loc_specs:
            loc, _ = Location.objects.get_or_create(
                city=vja,
                name=name,
                defaults={
                    "locality_type": ltype,
                    "latitude": lat,
                    "longitude": lng,
                    "zone_name": zone,
                    "is_popular_search": pop_search,
                    "description": desc,
                },
            )
            loc_objs[name] = loc

        seg_specs = [
            ("VJA-SEG-01", "Benz Circle - MG Road Corridor", "Arterial Road", "Benz Circle", "MG Road", 2.1, 6, 3600, 50, True, "Signalized Intersection", "Well Lit", "Good", "Central Zone", 1.25),
            ("VJA-SEG-02", "MG Road - PNBS Arterial", "Arterial Road", "MG Road", "Pandit Nehru Bus Station", 3.1, 6, 3400, 50, True, "Signalized Intersection", "Well Lit", "Good", "Central Zone", 1.15),
            ("VJA-SEG-03", "PNBS - Vijayawada Railway Station Link", "Arterial Road", "Pandit Nehru Bus Station", "Vijayawada Railway Station", 1.4, 4, 2400, 40, True, "Transit Bottleneck", "Well Lit", "Fair", "West-Central Zone", 1.20),
            ("VJA-SEG-04", "Vijayawada Railway Station - Eluru Road", "Arterial Road", "Vijayawada Railway Station", "Eluru Road", 1.6, 4, 2300, 40, True, "Commercial Junction", "Well Lit", "Fair", "Central Zone", 1.22),
            ("VJA-SEG-05", "Eluru Road - MG Road Cross Link", "Collector Road", "Eluru Road", "MG Road", 1.7, 4, 2100, 40, True, "Signalized Intersection", "Well Lit", "Good", "Central Zone", 1.05),
            ("VJA-SEG-06", "Eluru Road - Gunadala Corridor", "Arterial Road", "Eluru Road", "Gunadala", 2.8, 4, 2500, 50, True, "Signalized Intersection", "Moderate", "Fair", "North Zone", 1.08),
            ("VJA-SEG-07", "Gunadala - Ramavarappadu Ring (NH-16)", "National Highway", "Gunadala", "Ramavarappadu Ring", 2.7, 6, 4000, 60, True, "Rotary / Flyover", "Well Lit", "Good", "North-East Zone", 1.18),
            ("VJA-SEG-08", "Benz Circle - Ramavarappadu Inner Ring", "National Highway", "Benz Circle", "Ramavarappadu Ring", 3.6, 6, 4200, 60, True, "Flyover & Rotary", "Well Lit", "Good", "Central Zone", 1.28),
            ("VJA-SEG-09", "Benz Circle - Bandar Road (Patamata)", "Arterial Road", "Benz Circle", "Bandar Road", 1.1, 6, 3500, 50, True, "Signalized Intersection", "Well Lit", "Good", "South-East Zone", 1.24),
            ("VJA-SEG-10", "Bandar Road - Patamata Link", "Arterial Road", "Bandar Road", "Patamata", 1.2, 4, 2800, 50, True, "Commercial Junction", "Well Lit", "Good", "South-East Zone", 1.12),
            ("VJA-SEG-11", "Patamata - Auto Nagar Industrial Road", "Collector Road", "Patamata", "Auto Nagar", 1.6, 4, 2400, 45, True, "Industrial Junction", "Moderate", "Fair", "East Zone", 1.14),
            ("VJA-SEG-12", "Auto Nagar - Kanuru NH-65 Stretch", "National Highway", "Auto Nagar", "Kanuru", 2.1, 6, 3800, 60, True, "Highway Intersection", "Well Lit", "Good", "East Zone", 1.10),
            ("VJA-SEG-13", "Ramavarappadu Ring - Auto Nagar Bypass", "National Highway", "Ramavarappadu Ring", "Auto Nagar", 3.1, 4, 3100, 60, False, "Highway Merge", "Moderate", "Fair", "East Zone", 0.96),
            ("VJA-SEG-14", "Ramavarappadu Ring - Kanuru Outer Link", "Collector Road", "Ramavarappadu Ring", "Kanuru", 3.4, 4, 2600, 50, True, "Suburban Junction", "Moderate", "Good", "East Zone", 0.92),
            ("VJA-SEG-15", "PNBS - Prakasam Barrage Approach", "State Highway", "Pandit Nehru Bus Station", "Prakasam Barrage", 1.6, 4, 2700, 45, True, "Bridge Approach", "Well Lit", "Good", "West Zone", 1.16),
            ("VJA-SEG-16", "Prakasam Barrage - Bhavanipuram Link", "National Highway", "Prakasam Barrage", "Bhavanipuram", 2.4, 4, 3000, 50, True, "Highway Junction", "Moderate", "Fair", "West Zone", 1.04),
            ("VJA-SEG-17", "Vijayawada Railway Station - Bhavanipuram", "Arterial Road", "Vijayawada Railway Station", "Bhavanipuram", 3.2, 4, 2500, 45, True, "Railway Overbridge", "Moderate", "Fair", "West Zone", 1.08),
            ("VJA-SEG-18", "Bhavanipuram - Gollapudi NH-65", "National Highway", "Bhavanipuram", "Gollapudi", 2.5, 6, 3900, 60, True, "Highway Intersection", "Poorly Lit", "Fair", "North-West Zone", 1.02),
        ]

        seg_objs = []
        seg_intensity = {}
        for code, name, rtype, s_name, e_name, length_km, lanes, cap, spd, sig, jtype, light, surf, zone, mult in seg_specs:
            s_loc = loc_objs[s_name]
            e_loc = loc_objs[e_name]
            mid_lat = round((s_loc.latitude + e_loc.latitude) / 2 + rng.uniform(-0.0012, 0.0012), 6)
            mid_lng = round((s_loc.longitude + e_loc.longitude) / 2 + rng.uniform(-0.0012, 0.0012), 6)
            seg, _ = RoadSegment.objects.get_or_create(
                code=code,
                defaults={
                    "city": vja,
                    "name": name,
                    "road_type": rtype,
                    "start_location": s_loc,
                    "end_location": e_loc,
                    "start_lat": s_loc.latitude,
                    "start_lng": s_loc.longitude,
                    "end_lat": e_loc.latitude,
                    "end_lng": e_loc.longitude,
                    "geometry_coords": [
                        [s_loc.latitude, s_loc.longitude],
                        [mid_lat, mid_lng],
                        [e_loc.latitude, e_loc.longitude],
                    ],
                    "length_km": length_km,
                    "lanes": lanes,
                    "capacity_veh_per_hr": cap,
                    "speed_limit_kmph": spd,
                    "has_signal": sig,
                    "junction_type": jtype,
                    "lighting_quality": light,
                    "road_surface_condition": surf,
                    "zone_name": zone,
                    "data_source_type": "PUBLIC_HISTORICAL",
                    "source_name": "OpenStreetMap Vijayawada Corridor Geometry",
                },
            )
            seg_objs.append(seg)
            seg_intensity[seg.id] = mult

        now = timezone.localtime(timezone.now()).replace(minute=0, second=0, microsecond=0)

        if TrafficObservation.objects.filter(city=vja).count() == 0:
            self.stdout.write("4. Generating calibrated Vijayawada demonstration traffic observations (14 days)...")
            obs_batch = []
            weather_batch = []
            for day_offset in range(14, 0, -1):
                day_dt = now - timedelta(days=day_offset)
                is_holiday = day_offset in (5, 12)
                for hour in range(0, 24, 2):
                    obs_dt = day_dt.replace(hour=hour)
                    dow = obs_dt.weekday()
                    is_weekend = dow >= 5

                    # Weather profile
                    w_roll = rng.random()
                    if hour in (16, 18, 20) and w_roll < 0.16:
                        weather, temp, rain, vis = "Rain", 27.5, 6.4, 5.2
                    elif hour in (4, 6) and w_roll < 0.18:
                        weather, temp, rain, vis = "Fog", 23.0, 0.0, 3.8
                    elif w_roll < 0.35:
                        weather, temp, rain, vis = "Cloudy", 30.2, 0.2, 8.0
                    else:
                        weather, temp, rain, vis = "Clear", 33.4, 0.0, 9.8

                    weather_batch.append(
                        WeatherObservation(
                            city=vja,
                            observed_at=obs_dt,
                            condition=weather,
                            temperature_c=temp,
                            humidity_pct=78.0 if weather == "Rain" else 58.0,
                            precipitation_mm=rain,
                            visibility_km=vis,
                            wind_speed_kmph=round(rng.uniform(6, 18), 1),
                            data_source_type="SYNTHETIC_DEMO",
                            source_name="Vijayawada Climate Profile (Demo)",
                        )
                    )

                    # Diurnal demand curve (morning 8-10, evening 17-20)
                    if hour in (8, 10):
                        diurnal = 0.80
                    elif hour in (18, 20):
                        diurnal = 0.88
                    elif hour in (12, 14, 16):
                        diurnal = 0.62
                    elif hour in (6, 22):
                        diurnal = 0.38
                    else:
                        diurnal = 0.16

                    if is_weekend:
                        diurnal *= 0.84
                    if is_holiday:
                        diurnal *= 0.78
                    if weather == "Rain":
                        diurnal *= 1.12

                    for seg in seg_objs:
                        mult = seg_intensity[seg.id]
                        cong_pct = min(
                            97.0,
                            max(
                                8.0,
                                diurnal * 82.0 * mult + rng.gauss(0, 5.5),
                            ),
                        )
                        veh_count = max(80, int(seg.capacity_veh_per_hr * (cong_pct / 100.0) * rng.uniform(0.92, 1.08)))
                        two_w = int(veh_count * 0.56)
                        four_w = int(veh_count * 0.31)
                        heavy_v = max(0, veh_count - two_w - four_w)
                        avg_spd = round(
                            max(9.0, seg.speed_limit_kmph * (1.0 - 0.76 * (cong_pct / 100.0)) + rng.gauss(0, 1.8)),
                            1,
                        )
                        cong_lvl = (
                            "Severe" if cong_pct >= 78 else "High" if cong_pct >= 58 else "Moderate" if cong_pct >= 35 else "Low"
                        )
                        obs_batch.append(
                            TrafficObservation(
                                city=vja,
                                road_segment=seg,
                                location=seg.start_location,
                                observed_at=obs_dt,
                                hour_of_day=hour,
                                day_of_week=dow,
                                is_weekend=is_weekend,
                                is_holiday=is_holiday,
                                vehicle_count=veh_count,
                                two_wheeler_count=two_w,
                                four_wheeler_count=four_w,
                                heavy_vehicle_count=heavy_v,
                                avg_speed_kmph=avg_spd,
                                congestion_pct=round(cong_pct, 1),
                                congestion_level=cong_lvl,
                                weather_condition=weather,
                                data_source_type="SYNTHETIC_DEMO",
                                source_name="Vijayawada Calibrated Demonstration Traffic Dataset v1",
                                collection_date=obs_dt.date(),
                                reliability_score=0.74,
                            )
                        )
            WeatherObservation.objects.bulk_create(weather_batch, batch_size=500)
            TrafficObservation.objects.bulk_create(obs_batch, batch_size=500)

        if AccidentRecord.objects.filter(city=vja).count() == 0:
            self.stdout.write("5. Generating Vijayawada demonstration accident dataset & running DBSCAN/K-Means...")
            hotspot_weights = [
                ("Benz Circle - Ramavarappadu Inner Ring", 22),
                ("Benz Circle - MG Road Corridor", 18),
                ("Ramavarappadu Ring - Auto Nagar Bypass", 16),
                ("Auto Nagar - Kanuru NH-65 Stretch", 15),
                ("PNBS - Vijayawada Railway Station Link", 14),
                ("Vijayawada Railway Station - Eluru Road", 13),
                ("PNBS - Prakasam Barrage Approach", 12),
                ("Bhavanipuram - Gollapudi NH-65", 12),
                ("Benz Circle - Bandar Road (Patamata)", 10),
                ("Eluru Road - Gunadala Corridor", 8),
            ]
            seg_by_name = {s.name: s for s in seg_objs}
            acc_batch = []
            acc_types = [
                "Two-Wheeler Collision",
                "Rear-End Impact",
                "Side-Swipe at Junction",
                "Pedestrian Crossing Incident",
                "Heavy Vehicle Merge Collision",
            ]
            factors = [
                "Overspeeding / Signal Violation",
                "Sudden Lane Change",
                "Peak-Hour Bottleneck Tailgating",
                "Reduced Night Visibility",
                "Wet Road Skidding",
            ]
            for seg_name, cnt in hotspot_weights:
                seg = seg_by_name[seg_name]
                for _ in range(cnt):
                    day_back = rng.randint(1, 180)
                    hr = rng.choice([8, 9, 10, 14, 17, 18, 19, 20, 21, 22, 23])
                    occ_dt = (now - timedelta(days=day_back)).replace(hour=hr, minute=rng.randint(0, 59))
                    t = rng.uniform(0.1, 0.9)
                    lat = round(seg.start_lat + (seg.end_lat - seg.start_lat) * t + rng.gauss(0, 0.0014), 6)
                    lng = round(seg.start_lng + (seg.end_lng - seg.start_lng) * t + rng.gauss(0, 0.0014), 6)
                    sev_roll = rng.random()
                    if sev_roll < 0.11:
                        sev, cas, inj = "Fatal", 1, rng.randint(1, 2)
                    elif sev_roll < 0.36:
                        sev, cas, inj = "Severe", 0, rng.randint(2, 4)
                    elif sev_roll < 0.72:
                        sev, cas, inj = "Moderate", 0, rng.randint(1, 2)
                    else:
                        sev, cas, inj = "Minor", 0, rng.randint(0, 1)

                    weather = rng.choices(["Clear", "Cloudy", "Rain", "Fog"], weights=[0.6, 0.2, 0.14, 0.06])[0]
                    lighting = "Daylight" if 6 <= hr <= 18 else ("Dark - Lit" if seg.lighting_quality == "Well Lit" else "Dark - Poorly Lit")
                    acc_batch.append(
                        AccidentRecord(
                            city=vja,
                            road_segment=seg,
                            location=seg.start_location,
                            occurred_at=occ_dt,
                            latitude=lat,
                            longitude=lng,
                            severity=sev,
                            accident_type=rng.choice(acc_types),
                            vehicles_involved=rng.randint(1, 3),
                            casualties=cas,
                            injuries=inj,
                            road_type=seg.road_type,
                            road_condition="Wet" if weather == "Rain" else "Dry",
                            weather_condition=weather,
                            lighting_condition=lighting,
                            junction_type=seg.junction_type,
                            traffic_volume_at_time=int(seg.capacity_veh_per_hr * rng.uniform(0.55, 0.95)),
                            contributing_factor=rng.choice(factors),
                            data_source_type="SYNTHETIC_DEMO",
                            source_name="Vijayawada Road Safety Demonstration Dataset v1",
                            collection_date=occ_dt.date(),
                            reliability_score=0.75,
                        )
                    )
            AccidentRecord.objects.bulk_create(acc_batch, batch_size=200)
            detect_accident_hotspots(vja, algorithm="DBSCAN", eps_km=0.55, min_samples=3)
            detect_accident_hotspots(vja, algorithm="KMEANS", n_clusters=6)

        if Dataset.objects.count() == 0:
            self.stdout.write("6. Exporting & registering versioned demonstration datasets...")
            os.makedirs(settings.DATASETS_UPLOAD_DIR, exist_ok=True)
            traffic_csv = str(settings.DATASETS_UPLOAD_DIR / "vijayawada_traffic_demo_v1.csv")
            t_rows = list(
                TrafficObservation.objects.filter(city=vja)
                .values(
                    "road_segment__code",
                    "road_segment__name",
                    "observed_at",
                    "hour_of_day",
                    "day_of_week",
                    "vehicle_count",
                    "avg_speed_kmph",
                    "congestion_pct",
                    "congestion_level",
                    "weather_condition",
                )[:500]
            )
            t_df = pd.DataFrame(t_rows)
            t_df.to_csv(traffic_csv, index=False)
            t_analysis = analyze_dataframe(t_df, "historical_traffic")
            ds_t = Dataset.objects.create(
                name="Vijayawada Corridor Historical Traffic (Demo)",
                dataset_type="historical_traffic",
                city=vja,
                description="Calibrated demonstration dataset modeled on Vijayawada arterial demand patterns (labeled Synthetic Demo).",
                data_source_type="SYNTHETIC_DEMO",
                source_name="Vijayawada Calibrated Demonstration Traffic Dataset v1",
                collection_date=now.date(),
                geographical_coverage="Vijayawada Municipal Road Network (18 Segments)",
                reliability_score=0.74,
                created_by=created_users["data_scientist"],
            )
            DatasetVersion.objects.create(
                dataset=ds_t,
                version_number=1,
                file_path=traffic_csv,
                original_filename="vijayawada_traffic_demo_v1.csv",
                file_format="csv",
                row_count=t_analysis["row_count"],
                column_count=t_analysis["column_count"],
                columns_json=t_analysis["columns"],
                missing_values_count=t_analysis["missing_values_count"],
                duplicate_rows_count=t_analysis["duplicate_rows_count"],
                quality_score=t_analysis["quality_score"],
                quality_report_json=t_analysis["quality_report"],
                selected_features_json=t_analysis["columns"],
                validation_status="validated",
                uploaded_by=created_users["data_scientist"],
            )

            acc_csv = str(settings.DATASETS_UPLOAD_DIR / "vijayawada_accidents_demo_v1.csv")
            a_rows = list(
                AccidentRecord.objects.filter(city=vja).values(
                    "road_segment__code",
                    "occurred_at",
                    "latitude",
                    "longitude",
                    "severity",
                    "accident_type",
                    "road_type",
                    "weather_condition",
                    "lighting_condition",
                )
            )
            a_df = pd.DataFrame(a_rows)
            a_df.to_csv(acc_csv, index=False)
            a_analysis = analyze_dataframe(a_df, "accident_records")
            ds_a = Dataset.objects.create(
                name="Vijayawada Road Accident Records (Demo)",
                dataset_type="accident_records",
                city=vja,
                description="Demonstration road safety records across Vijayawada corridors for DBSCAN hotspot & risk classification.",
                data_source_type="SYNTHETIC_DEMO",
                source_name="Vijayawada Road Safety Demonstration Dataset v1",
                collection_date=now.date(),
                geographical_coverage="Vijayawada Urban & NH-16/NH-65 Corridors",
                reliability_score=0.75,
                created_by=created_users["data_scientist"],
            )
            DatasetVersion.objects.create(
                dataset=ds_a,
                version_number=1,
                file_path=acc_csv,
                original_filename="vijayawada_accidents_demo_v1.csv",
                file_format="csv",
                row_count=a_analysis["row_count"],
                column_count=a_analysis["column_count"],
                columns_json=a_analysis["columns"],
                missing_values_count=a_analysis["missing_values_count"],
                duplicate_rows_count=a_analysis["duplicate_rows_count"],
                quality_score=a_analysis["quality_score"],
                quality_report_json=a_analysis["quality_report"],
                selected_features_json=a_analysis["columns"],
                validation_status="validated",
                uploaded_by=created_users["data_scientist"],
            )

        self.stdout.write("7. Training initial ML models (Congestion RF/XGB, Risk LogReg/RF/XGB, Peak Forecast)...")
        from apps.ml_models.models import ModelVersion
        if ModelVersion.objects.count() == 0:
            train_congestion_model(algorithm="random_forest_regressor", user=super_admin, city_id=vja.id, auto_approve_activate=False)
            train_congestion_model(algorithm="xgboost_regressor", user=super_admin, city_id=vja.id, auto_approve_activate=True)
            train_accident_risk_model(algorithm="logistic_regression", user=super_admin, city_id=vja.id, auto_approve_activate=False)
            train_accident_risk_model(algorithm="random_forest_classifier", user=super_admin, city_id=vja.id, auto_approve_activate=False)
            train_accident_risk_model(algorithm="xgboost_classifier", user=super_admin, city_id=vja.id, auto_approve_activate=True)
            train_peak_forecast_model(user=super_admin, city_id=vja.id, auto_approve_activate=True)

        if TrafficAlert.objects.count() == 0:
            self.stdout.write("8. Seeding alerts, incidents, settings, and API configurations...")
            benz_seg = RoadSegment.objects.filter(code="VJA-SEG-08").first()
            mg_seg = RoadSegment.objects.filter(code="VJA-SEG-01").first()
            eluru_seg = RoadSegment.objects.filter(code="VJA-SEG-04").first()
            TrafficAlert.objects.create(
                city=vja,
                road_segment=benz_seg,
                location=loc_objs["Benz Circle"],
                alert_type="high_congestion",
                severity="critical",
                title="Peak Evening Bottleneck: Benz Circle - Ramavarappadu Inner Ring",
                message="Predicted & historical congestion consistently exceeds 78% between 17:30 and 20:30 IST.",
            )
            TrafficAlert.objects.create(
                city=vja,
                road_segment=eluru_seg,
                location=loc_objs["Vijayawada Railway Station"],
                alert_type="accident_hotspot",
                severity="high",
                title="High Two-Wheeler Accident Density near Railway Station - Eluru Road",
                message="DBSCAN clustering identified recurring evening collision concentration.",
            )
            TrafficAlert.objects.create(
                city=vja,
                road_segment=mg_seg,
                location=loc_objs["MG Road"],
                alert_type="high_risk_road",
                severity="medium",
                title="Commercial Signal Delay Advisory on MG Road",
                message="Moderate-to-high signal queue build-up near Siddhartha Nagar junction.",
            )

            inc1 = Incident.objects.create(
                city=vja,
                road_segment=benz_seg,
                location=loc_objs["Benz Circle"],
                title="Peak-hour lane bottleneck at Benz Circle flyover ramp",
                description="Heavy commercial & commuter merge slowing eastbound NH-16 traffic.",
                incident_type="congestion_bottleneck",
                priority="high",
                status="in_progress",
                latitude=16.4982,
                longitude=80.6571,
                reported_by=created_users["traffic_control_admin"],
                assigned_to=created_users["traffic_operations_officer"],
                operational_notes="Traffic marshals deployed at service lane entry; diversion advisory active.",
            )
            IncidentAssignment.objects.create(
                incident=inc1,
                officer=created_users["traffic_operations_officer"],
                assigned_by=created_users["traffic_control_admin"],
                notes="Monitor evening peak clearance.",
            )
            Incident.objects.create(
                city=vja,
                road_segment=eluru_seg,
                location=loc_objs["Eluru Road"],
                title="Signal timing malfunction at Eluru Road junction",
                description="Eastbound green phase stuck at 15s causing queue spillover toward Railway Station.",
                incident_type="signal_failure",
                priority="critical",
                status="reported",
                latitude=16.5131,
                longitude=80.6290,
                reported_by=created_users["public_user"],
                is_public_report=True,
            )

            UserNotification.objects.create(
                user=created_users["traffic_operations_officer"],
                title="Assigned Incident: Benz Circle Flyover Ramp",
                message="Please continue monitoring evening peak merge and update resolution notes.",
                category="incident",
                severity="warning",
                related_url="/alerts",
            )

        SystemSetting.objects.get_or_create(
            key="primary_city",
            defaults={"value": "Vijayawada", "category": "geography", "description": "Default analytical city focus."},
        )
        SystemSetting.objects.get_or_create(
            key="congestion_alert_threshold_pct",
            defaults={"value": "75", "category": "alerts", "description": "Congestion percentage triggering automated corridor alerts."},
        )
        SystemSetting.objects.get_or_create(
            key="allow_public_incident_reports",
            defaults={"value": "true", "category": "governance", "description": "Allow authenticated citizens to submit road incident reports."},
        )

        APIConfiguration.objects.get_or_create(
            name="OpenStreetMap Overpass Geometry",
            defaults={
                "provider": "OpenStreetMap Foundation",
                "base_url": "https://overpass-api.de/api/interpreter",
                "is_enabled": True,
                "rate_limit_per_min": 30,
                "status": "configured_offline_fallback",
                "notes": "Local Vijayawada OSM road geometry cached in database; works offline.",
            },
        )
        APIConfiguration.objects.get_or_create(
            name="IMD / OpenWeather Climate Feed",
            defaults={
                "provider": "OpenWeatherMap / IMD",
                "base_url": "https://api.openweathermap.org/data/2.5",
                "is_enabled": False,
                "rate_limit_per_min": 60,
                "status": "standby_key_not_configured",
                "notes": "Set OPENWEATHER_API_KEY in .env to enable live weather sync.",
            },
        )

        log_audit_event(
            action_type="PLATFORM_SEEDED",
            module="system",
            description="Initialized Vijayawada Smart Traffic & Accident Intelligence Platform data and ML models.",
            actor=super_admin,
        )
        self.stdout.write(self.style.SUCCESS("Seed complete! Platform ready."))
