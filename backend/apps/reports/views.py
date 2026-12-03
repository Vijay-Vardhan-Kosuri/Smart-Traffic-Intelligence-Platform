import os
from django.http import FileResponse
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.reports.models import Report
from apps.reports.serializers import ReportSerializer
from apps.reports.generator import generate_report_file
from apps.geospatial.models import City
from apps.core.permissions import HasPlatformPermission
from apps.audit.services import log_audit_event


class ReportViewSet(viewsets.ModelViewSet):
    queryset = Report.objects.select_related("city", "generated_by").all()
    serializer_class = ReportSerializer
    permission_classes = [IsAuthenticated, HasPlatformPermission]
    required_permission = "reports.generate"

    def create(self, request, *args, **kwargs):
        report_type = request.data.get("report_type", "city_traffic_summary")
        file_format = request.data.get("file_format", "pdf").lower()
        if file_format not in ("pdf", "csv", "xlsx"):
            return Response({"message": "Format must be pdf, csv, or xlsx."}, status=400)

        city_id = request.data.get("city_id")
        city = (
            City.objects.filter(id=city_id).first()
            if city_id
            else City.objects.filter(is_primary=True).first()
        )
        if not city:
            return Response({"message": "Valid city is required."}, status=400)

        title = request.data.get("title") or f"{city.name} - {report_type.replace('_', ' ').title()}"
        filters = {
            "date_from": request.data.get("date_from"),
            "date_to": request.data.get("date_to"),
            "road_segment_id": request.data.get("road_segment_id"),
            "locality": request.data.get("locality"),
        }

        out_path = generate_report_file(title, report_type, file_format, city, filters)
        report = Report.objects.create(
            title=title,
            report_type=report_type,
            file_format=file_format,
            city=city,
            filters_json=filters,
            file_path=out_path,
            generated_by=request.user,
        )
        log_audit_event(
            action_type="REPORT_GENERATED",
            module="reports",
            description=f"Generated {file_format.upper()} report '{title}'.",
            actor=request.user,
            request=request,
            target_type="Report",
            target_id=report.id,
        )
        return Response(ReportSerializer(report).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["get"])
    def download(self, request, pk=None):
        report = self.get_object()
        if not report.file_path or not os.path.exists(report.file_path):
            return Response({"message": "Report file not found."}, status=404)
        return FileResponse(
            open(report.file_path, "rb"),
            as_attachment=True,
            filename=os.path.basename(report.file_path),
        )
