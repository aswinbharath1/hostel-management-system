import csv
from datetime import date
from io import BytesIO

from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Sum, Q
from django.http import HttpResponse
from django.shortcuts import redirect, render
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


def _filter_dates(queryset, field, start, end):
    if start:
        queryset = queryset.filter(**{f"{field}__date__gte": start}) if field.endswith("_at") else queryset.filter(**{f"{field}__gte": start})
    if end:
        queryset = queryset.filter(**{f"{field}__date__lte": end}) if field.endswith("_at") else queryset.filter(**{f"{field}__lte": end})
    return queryset


def _report_rows(kind, start, end, building_id, category_id, status):
    User = get_user_model()
    headers, rows = [], []

    if kind == "occupancy":
        buildings = Building.objects.annotate(
            room_capacity=Sum("floors__rooms__capacity"),
            total_beds=Count("floors__rooms__beds", distinct=True),
            occupied=Count("floors__rooms__beds__allocations", filter=Q(floors__rooms__beds__allocations__is_active=True), distinct=True),
        ).order_by("name")
        if building_id:
            buildings = buildings.filter(id=building_id)
        headers = ["Block", "Room capacity", "Total beds", "Occupied beds", "Available beds", "Occupancy %"]
        for building in buildings:
            capacity = building.room_capacity or 0
            beds = building.total_beds or 0
            occupied = building.occupied or 0
            rows.append([building.name, capacity, beds, occupied, max(beds - occupied, 0), f"{(occupied / beds * 100):.1f}%" if beds else "0.0%"])

    elif kind == "resident_category":
        residents = User.objects.filter(role=User.Role.RESIDENT).select_related("category").values("category__name").annotate(total=Count("id")).order_by("category__name")
        if category_id:
            residents = residents.filter(category_id=category_id)
        if building_id:
            residents = residents.filter(allocations__is_active=True, allocations__bed__room__floor__building_id=building_id).distinct()
        headers = ["Resident category", "Residents"]
        rows = [[item["category__name"] or "Uncategorized", item["total"]] for item in residents]

    elif kind == "booking":
        bookings = AccommodationRequest.objects.select_related("resident").order_by("-created_at")
        if start:
            bookings = bookings.filter(requested_check_in__gte=start)
        if end:
            bookings = bookings.filter(requested_check_in__lte=end)
        if status:
            bookings = bookings.filter(status=status)
        headers = ["Request ID", "Resident", "Room type", "Requested check-in", "Expected check-out", "Status", "Submitted"]
        rows = [[b.id, b.resident.full_name or b.resident.username, b.get_preferred_room_type_display() if hasattr(b, "get_preferred_room_type_display") else b.preferred_room_type, b.requested_check_in, b.expected_check_out, b.get_status_display(), b.created_at.strftime("%Y-%m-%d")] for b in bookings]

    elif kind == "payment":
        payments = Payment.objects.select_related("fee__allocation__resident", "fee__allocation__bed__room__floor__building").order_by("-paid_at")
        if start:
            payments = payments.filter(paid_at__date__gte=start)
        if end:
            payments = payments.filter(paid_at__date__lte=end)
        if building_id:
            payments = payments.filter(fee__allocation__bed__room__floor__building_id=building_id)
        if category_id:
            payments = payments.filter(fee__allocation__resident__category_id=category_id)
        if status:
            matching_fees = [fee.id for fee in Fee.objects.select_related("allocation").all() if fee.status == status]
            payments = payments.filter(fee_id__in=matching_fees)
        headers = ["Payment ID", "Resident", "Block", "Fee period", "Amount received", "Method", "Transaction ref", "Paid at", "Fee status"]
        rows = [[p.id, p.fee.allocation.resident.full_name or p.fee.allocation.resident.username, p.fee.allocation.bed.room.floor.building.name, p.fee.period_start, p.amount, p.get_payment_method_display(), p.transaction_ref, timezone.localtime(p.paid_at).strftime("%Y-%m-%d %H:%M"), p.fee.status] for p in payments]

    elif kind == "complaint":
        complaints = Complaint.objects.select_related("resident", "handled_by").order_by("-created_at")
        if start:
            complaints = complaints.filter(created_at__date__gte=start)
        if end:
            complaints = complaints.filter(created_at__date__lte=end)
        if status:
            complaints = complaints.filter(status=status)
        if category_id:
            complaints = complaints.filter(resident__category_id=category_id)
        if building_id:
            complaints = complaints.filter(resident__allocations__bed__room__floor__building_id=building_id).distinct()
        headers = ["Complaint ID", "Resident", "Facility", "Title", "Status", "Assigned to", "Created"]
        rows = [[c.id, c.resident.full_name or c.resident.username, c.get_facility_display(), c.title, c.get_status_display(), c.handled_by.full_name if c.handled_by else "", c.created_at.strftime("%Y-%m-%d")] for c in complaints]

    elif kind == "visitor":
        visitors = Visitor.objects.select_related("resident").order_by("-check_in_at")
        if start:
            visitors = visitors.filter(check_in_at__date__gte=start)
        if end:
            visitors = visitors.filter(check_in_at__date__lte=end)
        if status == "IN":
            visitors = visitors.filter(check_out_at__isnull=True)
        elif status == "OUT":
            visitors = visitors.filter(check_out_at__isnull=False)
        if category_id:
            visitors = visitors.filter(resident__category_id=category_id)
        if building_id:
            visitors = visitors.filter(resident__allocations__bed__room__floor__building_id=building_id).distinct()
        headers = ["Visitor", "Phone", "Resident visited", "Relationship", "Check-in", "Check-out", "Visit purpose"]
        rows = [[v.visitor_name, v.phone_number, v.resident.full_name or v.resident.username, v.relationship, timezone.localtime(v.check_in_at).strftime("%Y-%m-%d %H:%M"), timezone.localtime(v.check_out_at).strftime("%Y-%m-%d %H:%M") if v.check_out_at else "Still inside", v.purpose] for v in visitors]

    elif kind == "allocation":
        allocations = Allocation.objects.select_related("resident", "bed__room__floor__building").order_by("-allocated_on")
        if start:
            allocations = allocations.filter(allocated_on__gte=start)
        if end:
            allocations = allocations.filter(allocated_on__lte=end)
        if building_id:
            allocations = allocations.filter(bed__room__floor__building_id=building_id)
        if category_id:
            allocations = allocations.filter(resident__category_id=category_id)
        if status == "ACTIVE":
            allocations = allocations.filter(is_active=True)
        elif status == "VACATED":
            allocations = allocations.filter(is_active=False)
        headers = ["Allocation ID", "Resident", "Block", "Room", "Bed", "Allocated", "Checked in", "Vacated", "Status"]
        rows = [[a.id, a.resident.full_name or a.resident.username, a.bed.room.floor.building.name, a.bed.room.room_number, a.bed.bed_number, a.allocated_on, a.checked_in_at.strftime("%Y-%m-%d %H:%M") if a.checked_in_at else "", a.vacated_on or "", "Active" if a.is_active else "Vacated"] for a in allocations]

    return headers, rows


@login_required
def warden_reports(request):
    User = get_user_model()
    if request.user.role != User.Role.WARDEN:
        return redirect("auth")

    kind = request.GET.get("type", "occupancy")
    if kind not in dict(REPORT_CHOICES):
        kind = "occupancy"
    start = _valid_date(request.GET.get("from"))
    end = _valid_date(request.GET.get("to"))
    building_id = request.GET.get("building") or ""
    category_id = request.GET.get("category") or ""
    status = request.GET.get("status", "").strip()
    headers, rows = _report_rows(kind, start, end, building_id, category_id, status)

    export = request.GET.get("export")
    if export == "csv":
        response = HttpResponse(content_type="text/csv; charset=utf-8")
        response["Content-Disposition"] = f'attachment; filename="{kind}-report-{timezone.localdate()}.csv"'
        response.write("\ufeff")
        writer = csv.writer(response)
        writer.writerow(headers)
        writer.writerows(rows)
        return response

    if export == "pdf":
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import landscape, A4
        from reportlab.lib.styles import getSampleStyleSheet
        from reportlab.lib.units import mm
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle

        output = BytesIO()
        doc = SimpleDocTemplate(output, pagesize=landscape(A4), rightMargin=10*mm, leftMargin=10*mm, topMargin=12*mm, bottomMargin=12*mm)
        styles = getSampleStyleSheet()
        story = [Paragraph(dict(REPORT_CHOICES)[kind] + " Report", styles["Title"]), Paragraph(f"Generated {timezone.localtime().strftime('%Y-%m-%d %H:%M')} | From: {start or '—'} | To: {end or '—'}", styles["Normal"]), Spacer(1, 6*mm)]
        data = [[Paragraph(str(cell), styles["BodyText"]) for cell in headers]]
        data += [[Paragraph(str(cell).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"), styles["BodyText"]) for cell in row] for row in rows]
        table = Table(data, repeatRows=1, hAlign="LEFT")
        table.setStyle(TableStyle([("BACKGROUND", (0,0), (-1,0), colors.HexColor("#263b55")), ("TEXTCOLOR", (0,0), (-1,0), colors.white), ("GRID", (0,0), (-1,-1), 0.35, colors.grey), ("VALIGN", (0,0), (-1,-1), "TOP"), ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.white, colors.HexColor("#f2f5f8")]), ("FONTSIZE", (0,0), (-1,-1), 7), ("LEFTPADDING", (0,0), (-1,-1), 4), ("RIGHTPADDING", (0,0), (-1,-1), 4)]))
        story.append(table)
        doc.build(story)
        response = HttpResponse(output.getvalue(), content_type="application/pdf")
        response["Content-Disposition"] = f'attachment; filename="{kind}-report-{timezone.localdate()}.pdf"'
        return response

    context = {
        "report_choices": REPORT_CHOICES,
        "selected_type": kind,
        "start_date": start.isoformat() if start else request.GET.get("from", ""),
        "end_date": end.isoformat() if end else request.GET.get("to", ""),
        "selected_building": building_id,
        "selected_category": category_id,
        "selected_status": status,
        "buildings": Building.objects.order_by("name"),
        "categories": ResidentCategory.objects.filter(is_active=True).order_by("name"),
        "headers": headers,
        "rows": rows[:250],
        "total_rows": len(rows),
    }
    return render(request, "wardens/reports.html", context)
