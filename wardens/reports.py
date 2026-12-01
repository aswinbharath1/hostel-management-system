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
        buildings = Building.objects.order_by("name")
        if building_id:
            buildings = buildings.filter(id=building_id)
        headers = ["Block", "Room capacity", "Total beds", "Occupied beds", "Available beds", "Occupancy %"]
        for building in buildings:
            rooms = Room.objects.filter(floor__building=building)
            capacity = sum(rooms.values_list("capacity", flat=True))
            bed_count = sum(rooms.annotate(bed_count=Count("beds")).values_list("bed_count", flat=True))
            occupied = Allocation.objects.filter(is_active=True, bed__room__floor__building=building).count()
            rows.append([building.name, capacity, bed_count, occupied, max(bed_count - occupied, 0), f"{(occupied / bed_count * 100):.1f}%" if bed_count else "0.0%"])

