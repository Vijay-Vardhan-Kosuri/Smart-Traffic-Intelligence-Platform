from django.utils import timezone
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response

from apps.alerts.models import TrafficAlert, Incident, IncidentAssignment
from apps.alerts.serializers import TrafficAlertSerializer, IncidentSerializer
from apps.accounts.models import User, UserNotification
from apps.geospatial.models import City, Location, RoadSegment
from apps.core.permissions import HasPlatformPermission, user_has_permission
from apps.audit.services import log_audit_event


class TrafficAlertViewSet(viewsets.ModelViewSet):
    queryset = TrafficAlert.objects.select_related("city", "road_segment", "location").all()
    serializer_class = TrafficAlertSerializer
    filterset_fields = ["city", "alert_type", "severity", "is_active"]

    def get_permissions(self):
        if self.request.method in ("GET", "HEAD", "OPTIONS"):
            return [AllowAny()]
        return [IsAuthenticated(), HasPlatformPermission()]

    required_permission = "incidents.operate"

    @action(detail=True, methods=["post"])
    def resolve(self, request, pk=None):
        if not user_has_permission(request.user, "incidents.operate"):
            return Response({"message": "Requires operational permission."}, status=403)
        alert = self.get_object()
        alert.is_active = False
        alert.resolved_at = timezone.now()
        alert.save(update_fields=["is_active", "resolved_at"])
        log_audit_event(
            action_type="ALERT_RESOLVED",
            module="alerts",
            description=f"Resolved alert '{alert.title}'.",
            actor=request.user,
            request=request,
            target_type="TrafficAlert",
            target_id=alert.id,
        )
        return Response(TrafficAlertSerializer(alert).data)


class IncidentViewSet(viewsets.ModelViewSet):
    queryset = Incident.objects.select_related(
        "city", "road_segment", "location", "reported_by", "assigned_to"
    ).prefetch_related("assignment_history").all()
    serializer_class = IncidentSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ["city", "status", "priority", "incident_type", "assigned_to"]
    search_fields = ["title", "description", "road_segment__name", "location__name"]

    def create(self, request, *args, **kwargs):
        if not user_has_permission(request.user, "incidents.report_public"):
            return Response({"message": "Permission required to report incidents."}, status=403)

        city_id = request.data.get("city")
        city = (
            City.objects.filter(id=city_id).first()
            if city_id
            else City.objects.filter(is_primary=True).first()
        )
        if not city:
            return Response({"message": "Valid city is required."}, status=400)

        seg = RoadSegment.objects.filter(id=request.data.get("road_segment")).first() if request.data.get("road_segment") else None
        loc = Location.objects.filter(id=request.data.get("location")).first() if request.data.get("location") else None

        lat = request.data.get("latitude")
        lng = request.data.get("longitude")
        if (lat is None or lng is None) and loc:
            lat, lng = loc.latitude, loc.longitude
        elif (lat is None or lng is None) and seg:
            lat = (seg.start_lat + seg.end_lat) / 2
            lng = (seg.start_lng + seg.end_lng) / 2

        is_public = bool(
            request.user.role and request.user.role.slug == "public_user"
        )
        incident = Incident.objects.create(
            city=city,
            road_segment=seg,
            location=loc,
            title=request.data.get("title", "Road Incident Report"),
            description=request.data.get("description", ""),
            incident_type=request.data.get("incident_type", "congestion_bottleneck"),
            priority=request.data.get("priority", "medium"),
            status="reported",
            latitude=float(lat) if lat is not None else city.center_lat,
            longitude=float(lng) if lng is not None else city.center_lng,
            reported_by=request.user,
            is_public_report=is_public,
        )
        log_audit_event(
            action_type="INCIDENT_REPORTED",
            module="alerts",
            description=f"Incident '{incident.title}' reported by {request.user.username}.",
            actor=request.user,
            request=request,
            target_type="Incident",
            target_id=incident.id,
        )
        return Response(IncidentSerializer(incident).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def update_status(self, request, pk=None):
        if not user_has_permission(request.user, "incidents.operate"):
            return Response({"message": "Requires Traffic Operations Officer or Admin permission."}, status=403)
        incident = self.get_object()
        new_status = request.data.get("status")
        notes = request.data.get("operational_notes")
        if new_status:
            incident.status = new_status
            if new_status == "resolved":
                incident.resolved_at = timezone.now()
        if notes is not None:
            incident.operational_notes = notes
        incident.save()
        log_audit_event(
            action_type="INCIDENT_UPDATED",
            module="alerts",
            description=f"Updated incident #{incident.id} status to '{incident.status}'.",
            actor=request.user,
            request=request,
            target_type="Incident",
            target_id=incident.id,
        )
        return Response(IncidentSerializer(incident).data)

    @action(detail=True, methods=["post"])
    def assign(self, request, pk=None):
        if not user_has_permission(request.user, "incidents.assign"):
            return Response({"message": "Requires Traffic Control Admin or Super Admin permission."}, status=403)
        incident = self.get_object()
        officer_id = request.data.get("officer_id")
        officer = User.objects.filter(id=officer_id, is_active=True).first()
        if not officer:
            return Response({"message": "Valid active officer_id is required."}, status=400)

        notes = request.data.get("notes", "")
        incident.assigned_to = officer
        if incident.status == "reported":
            incident.status = "acknowledged"
        incident.save(update_fields=["assigned_to", "status", "updated_at"])

        IncidentAssignment.objects.create(
            incident=incident,
            officer=officer,
            assigned_by=request.user,
            notes=notes,
        )
        UserNotification.objects.create(
            user=officer,
            title=f"Assigned Incident #{incident.id}: {incident.title}",
            message=notes or f"Priority: {incident.priority}. Please review and update operational status.",
            category="incident",
            severity="warning" if incident.priority in ("high", "critical") else "info",
            related_url="/alerts",
        )
        log_audit_event(
            action_type="INCIDENT_ASSIGNED",
            module="alerts",
            description=f"Assigned incident #{incident.id} to officer {officer.username}.",
            actor=request.user,
            request=request,
            target_type="Incident",
            target_id=incident.id,
        )
        return Response(IncidentSerializer(incident).data)
