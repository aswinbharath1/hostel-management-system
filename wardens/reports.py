import csv
from datetime import date
from io import BytesIO

from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.db.models import Count, F, Sum
from django.db.models.functions import Coalesce
from decimal import Decimal
from django.http import HttpResponse
from django.shortcuts import render
from django.utils import timezone

from accounts.models import ResidentCategory
from allocations.models import Allocation
from complaints.models import Complaint
from payments.models import Fee, Payment
from properties.models import Building, Room
from reservations.models import AccommodationRequest
from stays.models import Visitor


REPORT_CHOICES = [
    ("occupancy", "Occupancy"),
    ("resident_category", "Resident Category"),
    ("booking", "Booking"),
    ("payment", "Payment"),
    ("complaint", "Complaint"),
    ("visitor", "Visitor"),
    ("allocation", "Allocation"),
]


def _valid_date(value):
    try:
        return date.fromisoformat(value) if value else None
    except (TypeError, ValueError):
        return None



def _safe_csv_cell(value):
    """Prevent spreadsheet formula execution when opening exported CSV files."""
    if value is None:
        return ""
    text = str(value)
    probe = text.lstrip(" \t\r\n")
    if probe.startswith(("=", "+", "-", "@")):
        return "'" + text
    return text

def _filter_dates(queryset, field, start, end):
    if start:
        queryset = queryset.filter(**{f"{field}__gte": start})
    if end:
        queryset = queryset.filter(**{f"{field}__lte": end})
    return queryset


def _resident_filters(queryset, building_id, category_id):
    if building_id:
        queryset = queryset.filter(
            allocations__is_active=True,
            allocations__bed__room__floor__building_id=building_id,
        )
    if category_id:
        queryset = queryset.filter(category_id=category_id)
    return queryset.distinct()


def _report_rows(kind, start, end, building_id, category_id, status):
    User = get_user_model()
    headers, rows = [], []
    status = (status or "").strip().upper()

    if kind == "occupancy":
        buildings = Building.objects.order_by("name")
        if building_id:
            buildings = buildings.filter(pk=building_id)
        headers = ["Block", "Room capacity", "Total beds", "Occupied beds", "Available beds", "Occupancy %"]
        for building in buildings:
            rooms = Room.objects.filter(floor__building=building)
            capacity = sum(rooms.values_list("capacity", flat=True))
            bed_count = sum(rooms.annotate(bed_count=Count("beds")).values_list("bed_count", flat=True))
            occupied = Allocation.objects.filter(
                is_active=True, bed__room__floor__building=building
            ).count()
            available = max(bed_count - occupied, 0)
            percent = f"{occupied / bed_count * 100:.1f}%" if bed_count else "0.0%"
            rows.append([building.name, capacity, bed_count, occupied, available, percent])

    elif kind == "resident_category":
        headers = ["Resident category", "Resident count"]
        residents = User.objects.filter(role="RESIDENT").select_related("category")
        residents = _resident_filters(residents, building_id, category_id)
        if status:
            residents = residents.filter(is_active=status in {"ACTIVE", "TRUE", "1"})
        for category in ResidentCategory.objects.order_by("name"):
            count = residents.filter(category=category).count()
            if count or not category_id:
                rows.append([category.name, count])
        uncategorized = residents.filter(category__isnull=True).count()
        if uncategorized and not category_id:
            rows.append(["Uncategorized", uncategorized])

    elif kind == "booking":
        headers = ["Resident", "Room type", "Requested check-in", "Expected check-out", "Status", "Created"]
        items = AccommodationRequest.objects.select_related("resident").order_by("-created_at")
        if start:
            items = items.filter(created_at__date__gte=start)
        if end:
            items = items.filter(created_at__date__lte=end)
        if building_id:
            items = items.filter(resident__allocations__is_active=True,
                                 resident__allocations__bed__room__floor__building_id=building_id)
        if category_id:
            items = items.filter(resident__category_id=category_id)
        if status:
            items = items.filter(status=status)
        for item in items.distinct():
            rows.append([item.resident.full_name or item.resident.username,
                         item.get_preferred_room_type_display(), item.requested_check_in,
                         item.expected_check_out, item.get_status_display(), item.created_at])

    elif kind == "payment":
        headers = ["Resident", "Period", "Fee amount", "Paid amount", "Balance", "Payment method", "Transaction ref", "Paid at"]
        items = Payment.objects.select_related("fee__allocation__resident").order_by("-paid_at")
        if start:
            items = items.filter(paid_at__date__gte=start)
        if end:
            items = items.filter(paid_at__date__lte=end)
        if building_id:
            items = items.filter(fee__allocation__bed__room__floor__building_id=building_id)
        if category_id:
            items = items.filter(fee__allocation__resident__category_id=category_id)
        if status:
            today = timezone.localdate()
            matching_fees = Fee.objects.annotate(
                report_total_paid=Coalesce(
                    Sum("payments__amount"),
                    Decimal("0.00"),
                )
            )
            if status == "PAID":
                matching_fees = matching_fees.filter(
                    report_total_paid__gte=F("amount")
                )
            elif status == "OVERDUE":
                matching_fees = matching_fees.filter(
                    report_total_paid__lt=F("amount"),
                    due_date__lt=today,
                )
            elif status == "PARTIALLY_PAID":
                matching_fees = matching_fees.filter(
                    report_total_paid__gt=0,
                    report_total_paid__lt=F("amount"),
                    due_date__gte=today,
                )
            elif status == "PENDING":
                matching_fees = matching_fees.filter(
                    report_total_paid=0,
                    due_date__gte=today,
                )
            else:
                matching_fees = matching_fees.none()
            items = items.filter(fee_id__in=matching_fees.values("pk"))
        for payment in items:
            fee = payment.fee
            rows.append([fee.allocation.resident.full_name or fee.allocation.resident.username,
                         f"{fee.period_start} - {fee.period_end}", fee.amount,
                         fee.total_paid, fee.balance, payment.get_payment_method_display(),
                         payment.transaction_ref, payment.paid_at])

    elif kind == "complaint":
        headers = ["Resident", "Facility", "Title", "Status", "Created", "Updated"]
        items = Complaint.objects.select_related("resident").order_by("-created_at")
        if start:
            items = items.filter(created_at__date__gte=start)
        if end:
            items = items.filter(created_at__date__lte=end)
        if building_id:
            items = items.filter(resident__allocations__is_active=True,
                                 resident__allocations__bed__room__floor__building_id=building_id)
        if category_id:
            items = items.filter(resident__category_id=category_id)
        if status:
            items = items.filter(status=status)
        for item in items.distinct():
            rows.append([item.resident.full_name or item.resident.username,
                         item.get_facility_display(), item.title, item.get_status_display(),
                         item.created_at, item.updated_at])

    elif kind == "visitor":
        headers = ["Visitor", "Resident", "Relationship", "Phone", "Purpose", "Check-in", "Check-out"]
        items = Visitor.objects.select_related("resident").order_by("-check_in_at")
        if start:
            items = items.filter(check_in_at__date__gte=start)
        if end:
            items = items.filter(check_in_at__date__lte=end)
        if building_id:
            items = items.filter(resident__allocations__is_active=True,
                                 resident__allocations__bed__room__floor__building_id=building_id)
        if category_id:
            items = items.filter(resident__category_id=category_id)
        if status in {"IN", "CHECKED_IN", "ACTIVE"}:
            items = items.filter(check_out_at__isnull=True)
        elif status in {"OUT", "CHECKED_OUT"}:
            items = items.filter(check_out_at__isnull=False)
        for item in items.distinct():
            rows.append([item.visitor_name, item.resident.full_name or item.resident.username,
                         item.relationship, item.phone_number, item.purpose,
                         item.check_in_at, item.check_out_at or "Still checked in"])

    elif kind == "allocation":
        headers = ["Resident", "Block", "Floor", "Room", "Bed", "Allocated on", "Vacated on", "Status"]
        items = Allocation.objects.select_related(
            "resident", "bed__room__floor__building"
        ).order_by("-allocated_on")
        if start:
            items = items.filter(allocated_on__gte=start)
        if end:
            items = items.filter(allocated_on__lte=end)
        if building_id:
            items = items.filter(bed__room__floor__building_id=building_id)
        if category_id:
            items = items.filter(resident__category_id=category_id)
        if status:
            items = items.filter(is_active=status in {"ACTIVE", "TRUE", "1"})
        for item in items:
            rows.append([item.resident.full_name or item.resident.username,
                         item.bed.room.floor.building.name, item.bed.room.floor.floor_number,
                         item.bed.room.room_number, item.bed.bed_number, item.allocated_on,
                         item.vacated_on or "—", "Active" if item.is_active else "Vacated"])

    return headers, rows


@login_required
def warden_reports(request):
    if getattr(request.user, "role", None) != "WARDEN":
        return HttpResponse("Forbidden", status=403)

    kind = request.GET.get("type", "")
    if kind not in dict(REPORT_CHOICES):
        kind = ""
    start = _valid_date(request.GET.get("from"))
    end = _valid_date(request.GET.get("to"))
    if start and end and start > end:
        start, end = end, start
    raw_building_id = request.GET.get("building", "").strip()
    raw_category_id = request.GET.get("category", "").strip()

    def valid_existing_id(raw_value, model):
        if not raw_value:
            return None
        try:
            parsed = int(raw_value)
        except (TypeError, ValueError):
            return None
        return parsed if parsed > 0 and model.objects.filter(pk=parsed).exists() else None

    building_id = valid_existing_id(raw_building_id, Building)
    category_id = valid_existing_id(raw_category_id, ResidentCategory)
    status = request.GET.get("status", "").strip()

    headers, all_rows = _report_rows(kind, start, end, building_id, category_id, status) if kind else ([], [])
    export = request.GET.get("export", "").lower()
    title = dict(REPORT_CHOICES).get(kind, "Report")

    if export == "csv":
        response = HttpResponse(content_type="text/csv; charset=utf-8")
        response["Content-Disposition"] = f'attachment; filename="{kind}_report.csv"'
        writer = csv.writer(response)
        writer.writerow([_safe_csv_cell(value) for value in headers])
        writer.writerows([_safe_csv_cell(value) for value in row] for row in all_rows)
        return response

    if export == "pdf":
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import landscape, A4
        from reportlab.lib.styles import getSampleStyleSheet
        from reportlab.lib.units import mm
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle

        buffer = BytesIO()
        document = SimpleDocTemplate(buffer, pagesize=landscape(A4), leftMargin=12*mm,
                                    rightMargin=12*mm, topMargin=12*mm, bottomMargin=12*mm)
        styles = getSampleStyleSheet()
        story = [Paragraph(f"HostelMate - {title} Report", styles["Title"]),
                 Paragraph(f"Generated {timezone.localtime().strftime('%d %b %Y, %I:%M %p')}", styles["Normal"]),
                 Spacer(1, 6*mm)]
        data = [headers] + [[str(value) if value is not None else "—" for value in row] for row in all_rows]
        table = Table(data, repeatRows=1)
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e9eef5")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#1f2937")),
            ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#cbd5e1")),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 7),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
        ]))
        story.append(table)
        document.build(story)
        response = HttpResponse(buffer.getvalue(), content_type="application/pdf")
        response["Content-Disposition"] = f'attachment; filename="{kind}_report.pdf"'
        return response

    buildings = Building.objects.order_by("name")
    categories = ResidentCategory.objects.filter(is_active=True).order_by("name")
    return render(request, "wardens/reports.html", {
        "report_choices": REPORT_CHOICES,
        "selected_type": kind,
        "selected_label": title,
        "generated_at": timezone.localtime(),
        "start_date": start.isoformat() if start else "",
        "end_date": end.isoformat() if end else "",
        "selected_building": building_id or "",
        "selected_category": category_id or "",
        "selected_status": status,
        "buildings": buildings,
        "categories": categories,
        "headers": headers,
        "rows": all_rows[:250],
        "total_rows": len(all_rows),
    })
