import os
import csv
import uuid
from django.conf import settings
from django.db.models import Avg, Count, Max
from django.utils import timezone
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle

from apps.geospatial.models import City, RoadSegment
from apps.traffic.models import TrafficObservation
from apps.accidents.models import AccidentRecord, AccidentHotspot
from apps.ml_models.models import ModelVersion


def build_report_dataset(report_type: str, city: City, filters: dict):
    date_from = filters.get("date_from")
    date_to = filters.get("date_to")
    segment_id = filters.get("road_segment_id")

    if report_type in ("city_traffic_summary", "congestion_analysis", "peak_hour_forecast"):
        qs = TrafficObservation.objects.filter(city=city).select_related("road_segment")
        if date_from:
            qs = qs.filter(observed_at__date__gte=date_from)
        if date_to:
            qs = qs.filter(observed_at__date__lte=date_to)
        if segment_id:
            qs = qs.filter(road_segment_id=segment_id)

        rows = list(
            qs.values("road_segment__code", "road_segment__name", "road_segment__road_type")
            .annotate(
                observations=Count("id"),
                avg_volume=Avg("vehicle_count"),
                avg_speed=Avg("avg_speed_kmph"),
                avg_congestion=Avg("congestion_pct"),
                max_congestion=Max("congestion_pct"),
            )
            .order_by("-avg_congestion")
        )
        headers = [
            "Segment Code",
            "Corridor / Road Segment",
            "Road Type",
            "Observations",
            "Avg Volume (veh/hr)",
            "Avg Speed (km/h)",
            "Avg Congestion (%)",
            "Peak Congestion (%)",
        ]
        table_rows = [
            [
                r["road_segment__code"],
                r["road_segment__name"],
                r["road_segment__road_type"],
                r["observations"],
                round(r["avg_volume"] or 0),
                round(r["avg_speed"] or 0, 1),
                round(r["avg_congestion"] or 0, 1),
                round(r["max_congestion"] or 0, 1),
            ]
            for r in rows
        ]
        summary_lines = [
            f"City Coverage: {city.name}, {city.state}",
            f"Total Road Segments Analyzed: {len(table_rows)}",
            f"Total Observations Included: {sum(r['observations'] for r in rows)}",
            "Provenance: Calibrated Vijayawada Demonstration & Uploaded Datasets",
        ]
        return headers, table_rows, summary_lines

    if report_type in ("accident_analysis", "high_risk_road"):
        qs = AccidentRecord.objects.filter(city=city).select_related("road_segment")
        if date_from:
            qs = qs.filter(occurred_at__date__gte=date_from)
        if date_to:
            qs = qs.filter(occurred_at__date__lte=date_to)
        if segment_id:
            qs = qs.filter(road_segment_id=segment_id)

        rows = list(
            qs.values("road_segment__code", "road_segment__name", "severity")
            .annotate(incident_count=Count("id"))
            .order_by("-incident_count")
        )
        headers = ["Segment Code", "Road Segment", "Severity", "Recorded Accidents"]
        table_rows = [
            [r["road_segment__code"], r["road_segment__name"], r["severity"], r["incident_count"]]
            for r in rows
        ]
        summary_lines = [
            f"City Coverage: {city.name}, {city.state}",
            f"Total Accident Records Analyzed: {qs.count()}",
            "Note: Historical safety dataset for analytical road safety planning.",
        ]
        return headers, table_rows, summary_lines

    if report_type == "accident_hotspot":
        qs = AccidentHotspot.objects.filter(city=city, is_active=True).order_by("-risk_score")
        headers = [
            "Hotspot Cluster",
            "Algorithm",
            "Accidents",
            "Fatal",
            "Severe",
            "Risk Score",
            "Risk Category",
            "Dominant Type",
        ]
        table_rows = [
            [
                h.name,
                h.algorithm,
                h.accident_count,
                h.fatal_count,
                h.severe_count,
                round(h.risk_score, 1),
                h.risk_category,
                h.dominant_accident_type,
            ]
            for h in qs
        ]
        summary_lines = [
            f"City Coverage: {city.name}, {city.state}",
            f"Active Spatial Hotspot Clusters: {qs.count()}",
        ]
        return headers, table_rows, summary_lines

    # ml_model_performance
    versions = ModelVersion.objects.select_related("ml_model").all()
    headers = [
        "Model Name",
        "Task",
        "Algorithm",
        "Version",
        "Status",
        "Active",
        "Train Rows",
        "Test Rows",
        "Metrics",
    ]
    table_rows = [
        [
            v.ml_model.name,
            v.ml_model.task_type,
            v.ml_model.algorithm,
            v.version_tag,
            v.approval_status,
            "Yes" if v.is_active else "No",
            v.train_rows,
            v.test_rows,
            ", ".join(f"{k}={val}" for k, val in v.metrics_json.items() if k != "confusion_matrix"),
        ]
        for v in versions
    ]
    summary_lines = [
        "ML Model Governance & Chronological Validation Performance Summary",
        f"Total Registered Versions: {versions.count()}",
    ]
    return headers, table_rows, summary_lines


def generate_report_file(title: str, report_type: str, file_format: str, city: City, filters: dict) -> str:
    os.makedirs(settings.REPORTS_OUTPUT_DIR, exist_ok=True)
    headers, rows, summary_lines = build_report_dataset(report_type, city, filters)
    filename = f"{report_type}_{uuid.uuid4().hex[:8]}.{file_format}"
    out_path = str(settings.REPORTS_OUTPUT_DIR / filename)

    if file_format == "csv":
        with open(out_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow([title])
            for line in summary_lines:
                writer.writerow([line])
            writer.writerow([])
            writer.writerow(headers)
            writer.writerows(rows)
        return out_path

    if file_format == "xlsx":
        wb = Workbook()
        ws = wb.active
        ws.title = "Analytical Report"
        ws.append([title])
        ws["A1"].font = Font(bold=True, size=14, color="0F766E")
        for line in summary_lines:
            ws.append([line])
        ws.append([])
        ws.append(headers)
        header_row_idx = ws.max_row
        fill = PatternFill(start_color="0F766E", end_color="0F766E", fill_type="solid")
        for col_idx in range(1, len(headers) + 1):
            cell = ws.cell(row=header_row_idx, column=col_idx)
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = fill
        for row in rows:
            ws.append(row)
        wb.save(out_path)
        return out_path

    # PDF via ReportLab
    doc = SimpleDocTemplate(out_path, pagesize=A4)
    styles = getSampleStyleSheet()
    elements = [
        Paragraph(f"<b>Smart Traffic & Accident Intelligence Platform</b>", styles["Title"]),
        Paragraph(f"<b>{title}</b>", styles["Heading2"]),
        Paragraph(
            f"Generated: {timezone.localtime(timezone.now()).strftime('%Y-%m-%d %H:%M %Z')}",
            styles["Normal"],
        ),
        Spacer(1, 10),
    ]
    for line in summary_lines:
        elements.append(Paragraph(line, styles["Normal"]))
    elements.append(Spacer(1, 14))

    table_data = [headers] + (rows[:45] if rows else [["No records matched filters"]])
    t = Table(table_data, repeatRows=1)
    t.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0F766E")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#D1D5DB")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F9FAFB")]),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ]
        )
    )
    elements.append(t)
    doc.build(elements)
    return out_path
