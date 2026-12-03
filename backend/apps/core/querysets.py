"""Reusable QuerySet helpers for active corridors and open incidents."""
from django.db import models


class ActiveCityScopedQuerySet(models.QuerySet):
    def active_only(self):
        return self.filter(is_active=True)

    def for_city(self, city_id: int):
        return self.filter(city_id=city_id)

    def open_incidents(self):
        return self.exclude(status__in=["resolved", "dismissed"])
