from django.db import models

DATA_SOURCE_CHOICES = [
    ("REAL_VERIFIED", "Real Verified Data"),
    ("PUBLIC_HISTORICAL", "Publicly Sourced Historical Data"),
    ("SYNTHETIC_DEMO", "Synthetic Demonstration Data"),
    ("MODEL_PREDICTED", "Model-Generated Prediction"),
]


class City(models.Model):
    name = models.CharField(max_length=100, unique=True, db_index=True)
    state = models.CharField(max_length=100, default="Andhra Pradesh")
    country = models.CharField(max_length=100, default="India")
    center_lat = models.FloatField()
    center_lng = models.FloatField()
    default_zoom = models.PositiveSmallIntegerField(default=13)
    boundary_geojson = models.JSONField(default=dict, blank=True)
    population_est = models.PositiveIntegerField(null=True, blank=True)
    is_primary = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "geo_cities"
        ordering = ["-is_primary", "name"]

    def __str__(self):
        return f"{self.name}, {self.state}"


class Location(models.Model):
    LOCALITY_TYPES = [
        ("Junction", "Junction"),
        ("Corridor", "Corridor"),
        ("Locality", "Locality"),
        ("Transit Hub", "Transit Hub"),
        ("Bridge", "Bridge"),
    ]
    city = models.ForeignKey(City, on_delete=models.CASCADE, related_name="locations")
    name = models.CharField(max_length=150, db_index=True)
    locality_type = models.CharField(max_length=40, choices=LOCALITY_TYPES, default="Junction")
    latitude = models.FloatField(db_index=True)
    longitude = models.FloatField(db_index=True)
    zone_name = models.CharField(max_length=100, default="Central Zone")
    osm_id = models.CharField(max_length=64, blank=True)
    description = models.TextField(blank=True)
    is_popular_search = models.BooleanField(default=False)

    class Meta:
        db_table = "geo_locations"
        unique_together = ("city", "name")
        ordering = ["name"]
        indexes = [
            models.Index(fields=["city", "zone_name"], name="idx_geo_loc_city_zone"),
        ]

    def __str__(self):
        return f"{self.name} ({self.city.name})"


class RoadSegment(models.Model):
    ROAD_TYPES = [
        ("National Highway", "National Highway"),
        ("State Highway", "State Highway"),
        ("Arterial Road", "Arterial Road"),
        ("Collector Road", "Collector Road"),
        ("Urban Street", "Urban Street"),
    ]
    SURFACE_CHOICES = [
        ("Good", "Good"),
        ("Fair", "Fair"),
        ("Poor", "Poor"),
    ]
    LIGHTING_CHOICES = [
        ("Well Lit", "Well Lit"),
        ("Moderate", "Moderate"),
        ("Poorly Lit", "Poorly Lit"),
    ]

    city = models.ForeignKey(City, on_delete=models.CASCADE, related_name="road_segments")
    code = models.CharField(max_length=40, unique=True, db_index=True)
    name = models.CharField(max_length=180, db_index=True)
    road_type = models.CharField(max_length=50, choices=ROAD_TYPES, default="Arterial Road")
    start_location = models.ForeignKey(
        Location, on_delete=models.SET_NULL, null=True, blank=True, related_name="outgoing_segments"
    )
    end_location = models.ForeignKey(
        Location, on_delete=models.SET_NULL, null=True, blank=True, related_name="incoming_segments"
    )
    start_lat = models.FloatField()
    start_lng = models.FloatField()
    end_lat = models.FloatField()
    end_lng = models.FloatField()
    geometry_coords = models.JSONField(default=list)
    length_km = models.FloatField(default=1.5)
    lanes = models.PositiveSmallIntegerField(default=4)
    capacity_veh_per_hr = models.PositiveIntegerField(default=2400)
    speed_limit_kmph = models.PositiveSmallIntegerField(default=50)
    has_signal = models.BooleanField(default=True)
    junction_type = models.CharField(max_length=60, default="Signalized Intersection")
    lighting_quality = models.CharField(max_length=30, choices=LIGHTING_CHOICES, default="Well Lit")
    road_surface_condition = models.CharField(max_length=30, choices=SURFACE_CHOICES, default="Good")
    zone_name = models.CharField(max_length=100, default="Central Zone")
    data_source_type = models.CharField(
        max_length=30, choices=DATA_SOURCE_CHOICES, default="PUBLIC_HISTORICAL"
    )
    source_name = models.CharField(
        max_length=180, default="OpenStreetMap Vijayawada Road Geometry"
    )
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "geo_road_segments"
        ordering = ["code"]

    def __str__(self):
        return f"{self.code} - {self.name}"


class WeatherObservation(models.Model):
    city = models.ForeignKey(City, on_delete=models.CASCADE, related_name="weather_observations")
    observed_at = models.DateTimeField(db_index=True)
    condition = models.CharField(max_length=60, default="Clear")
    temperature_c = models.FloatField(default=31.0)
    humidity_pct = models.FloatField(default=62.0)
    precipitation_mm = models.FloatField(default=0.0)
    visibility_km = models.FloatField(default=9.5)
    wind_speed_kmph = models.FloatField(default=11.0)
    data_source_type = models.CharField(
        max_length=30, choices=DATA_SOURCE_CHOICES, default="SYNTHETIC_DEMO"
    )
    source_name = models.CharField(
        max_length=180, default="IMD Climate Profile Calibration (Demo)"
    )

    class Meta:
        db_table = "geo_weather_observations"
        ordering = ["-observed_at"]
