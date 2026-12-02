from django.shortcuts import get_object_or_404, render, redirect
from django.contrib.auth.decorators import login_required
from accounts.models import ResidentCategory
from django.contrib.auth import get_user_model
from django.contrib import messages
from django.utils.dateparse import parse_date
from django.utils import timezone
from django.core.exceptions import ValidationError
from decimal import Decimal
from payments.models import Fee, RentAdvance
from allocations.models import Allocation
from properties.models import Room
from reservations.models import AccommodationRequest, Reservation
from payments.models import Payment, RentAdvance    
User = get_user_model()
from complaints.models import Complaint
from django.urls import reverse
from notices.models import Notice
from django.db.models import Q
import re
from residents.models import VacateRequest, Attendance
from notifications.services import notify_staff








@login_required
def resident_dashboard(request):
    if not request.user.profile_completed:
        return redirect('complete_profile')

    # Get the resident's active room allocation
    active_allocation = Allocation.objects.filter(
        resident=request.user,
        is_active=True
    ).select_related(
        'bed',
        'bed__room',
        'bed__room__floor',
        'bed__room__floor__building'
    ).first()

    # Get the resident's most recent completed allocation
    previous_allocation = Allocation.objects.filter(
        resident=request.user,
        is_active=False,
        vacated_on__isnull=False
    ).order_by('-vacated_on').first()

    # Determine stay status
    if active_allocation:
        stay_status = 'Active'
    elif previous_allocation:
        stay_status = 'Completed'
    else:
        stay_status = 'Not Started'

    # Advance card shows the active allocation's advance, or the latest completed stay.
    advance_allocation = active_allocation or previous_allocation
    resident_advance = (
        RentAdvance.objects.filter(
            allocation=advance_allocation,
            is_paid=True
        ).first()
        if advance_allocation else None
    )
    advance_amount = resident_advance.amount if resident_advance else Decimal('0.00')
    advance_remaining = resident_advance.remaining_amount if resident_advance else Decimal('0.00')
    pending_vacate_request = (
        VacateRequest.objects.filter(
            allocation=active_allocation,
            status=VacateRequest.Status.PENDING
        ).first()
        if active_allocation else None
    )

    # Calculate total outstanding rent
    fees = Fee.objects.filter(
        allocation__resident=request.user
    )

    pending_rent = sum(
        (fee.balance for fee in fees),
        Decimal('0.00')
    )

    # Count pending complaints
    pending_complaints = Complaint.objects.filter(
        resident=request.user,
        status__in=['SENT', 'REVIEWING', 'IN_PROGRESS']
    ).count()

    # Get the latest notices visible to this resident
    now = timezone.now()

    latest_notices = Notice.objects.filter(
        is_published=True,
        is_active=True
    ).filter(
        Q(expires_at__isnull=True) | Q(expires_at__gt=now)
    )

    if request.user.category:
        latest_notices = latest_notices.filter(
            Q(target_category__isnull=True)
            | Q(target_category=request.user.category)
        )
    else:
        latest_notices = latest_notices.filter(
            target_category__isnull=True
        )

    latest_notices = latest_notices.order_by(
        '-created_at'
    )[:3]


    # Get resident category
    category = request.user.category

    if category:
        category_name = category.name
        category_key = (
            category.slug + ' ' + category.name
        ).lower()
    else:
        category_name = 'General Resident'
        category_key = ''

    # Default dashboard content
    category_heading = 'Your Hostel Stay'
    category_description = (
        'Manage your accommodation, payments and hostel services.'
    )

    # Category-specific dashboard content
    if 'student' in category_key:
        category_heading = 'Student Accommodation'
        category_description = (
            'Keep track of your room, hostel fees and student accommodation.'
        )

    elif 'job' in category_key or 'seeker' in category_key:
        category_heading = 'Job Seeker Accommodation'
        category_description = (
            'Manage your stay while preparing for interviews and job opportunities.'
        )

    elif 'working' in category_key or 'professional' in category_key:
        category_heading = 'Professional Accommodation'
        category_description = (
            'Manage your accommodation and rent during your professional stay.'
        )

    elif 'exam' in category_key or 'aspirant' in category_key:
        category_heading = 'Exam Preparation Stay'
        category_description = (
            'Keep your accommodation organised during your exam preparation.'
        )

    elif 'intern' in category_key or 'trainee' in category_key:
        category_heading = 'Internship & Training Stay'
        category_description = (
            'Manage your room and payments during your training period.'
        )

    elif 'business' in category_key:
        category_heading = 'Business Stay'
        category_description = (
            'Access your accommodation and payment details during your stay.'
        )

    elif 'medical' in category_key:
        category_heading = 'Medical Stay'
        category_description = (
            'Manage your accommodation and stay details during your visit.'
        )

    elif 'temporary' in category_key:
        category_heading = 'Temporary Accommodation'
        category_description = (
            'Check your room allocation and manage your temporary stay.'
        )

    # Quick actions use existing pages only
    quick_actions = [
        {
            'label': 'Accommodation',
            'description': 'View or request accommodation',
            'url': reverse('resident_accommodation_request'),
            'icon': 'fa-bed',
        },
        {
            'label': 'Rent & Payments',
            'description': 'Check rent and payment history',
            'url': reverse('resident_rent_payments'),
            'icon': 'fa-wallet',
        },
        {
            'label': 'Complaints',
            'description': 'Submit or track complaints',
            'url': reverse('resident_complaints'),
            'icon': 'fa-comments',
        },
        {
            'label': 'My Profile',
            'description': 'View your personal details',
            'url': reverse('resident_profile'),
            'icon': 'fa-user',
        },
    ]

    if category and category.attendance_enabled:
        quick_actions.insert(1, {
            'label': 'My Attendance',
            'description': 'View your attendance record',
            'url': reverse('resident_attendance'),
            'icon': 'fa-calendar-check',
        })

    context = {
        'active_allocation': active_allocation,
        'pending_rent': pending_rent,
        'advance_amount': advance_amount,
        'advance_remaining': advance_remaining,
        'pending_vacate_request': pending_vacate_request,
        'stay_status': stay_status,
        'pending_complaints': pending_complaints,
        'latest_notices': latest_notices,
        'category_name': category_name,
        'category_heading': category_heading,
        'category_description': category_description,
        'quick_actions': quick_actions,
    }

    return render(
        request,
        'residents/dashboard.html',
        context
    )


@login_required
def resident_profile(request):
    if not request.user.profile_completed:
        return redirect('complete_profile')

    categories = list(
        ResidentCategory.objects.filter(is_active=True)
    )

    # Include the resident's existing category if inactive.
    if request.user.category and not request.user.category.is_active:
        if request.user.category not in categories:
            categories.append(request.user.category)

    category_fields_data = {}

    for category in categories:
        category_fields_data[str(category.id)] = [
            {
                'key': field.field_key,
                'label': field.label,
                'type': field.field_type.lower(),
                'is_year': bool(
                    field.field_type.upper() == 'NUMBER'
                    and re.search(r'year|graduat', f'{field.field_key} {field.label}', re.IGNORECASE)
                ),
            }
            for field in category.custom_fields.filter(is_active=True)
        ]

    return render(request, 'residents/profile.html', {
        'categories': categories,
        'gender_choices': User.Gender.choices,
        'category_fields_data': category_fields_data,
    })


@login_required
def accommodation_request(request):

    if request.user.role != User.Role.RESIDENT:
        return redirect('auth')

    if not request.user.profile_completed:
        return redirect('complete_profile')

    if request.method == 'POST':

        room_type = request.POST.get('preferred_room_type')
        check_in = parse_date(request.POST.get('requested_check_in', ''))
        check_out = parse_date(request.POST.get('expected_check_out', ''))
        notes = request.POST.get('additional_notes', '').strip()

        valid_room_types = dict(Room.RoomType.choices)

        if room_type not in valid_room_types:
            messages.error(request, 'Please select a valid room type.')

        elif not check_in or not check_out:
            messages.error(request, 'Please enter valid dates.')

        elif check_in < timezone.localdate():
            messages.error(request, 'Check-in date cannot be in the past.')

        elif check_out <= check_in:
            messages.error(
                request,
                'Expected check-out must be after check-in.'
            )

        else:
            accommodation = AccommodationRequest(
                resident=request.user,
                preferred_room_type=room_type,
                requested_check_in=check_in,
                expected_check_out=check_out,
                additional_notes=notes,
            )

            try:
                accommodation.full_clean()
                accommodation.save()
                notify_staff(
                    'New accommodation request',
                    f'{request.user.full_name or request.user.username} submitted an accommodation request.',
                    '/wardens/accommodation-requests/'
                )

                messages.success(
                    request,
                    'Your accommodation request has been submitted successfully.'
                )
                return redirect('resident_accommodation_request')

            except ValidationError as error:
                for field_errors in error.message_dict.values():
                    for error_message in field_errors:
                        messages.error(request, error_message)

    
    requests = AccommodationRequest.objects.filter(
        resident=request.user
    ).select_related(
        'reservation'
    ).order_by('-created_at')

    active_allocation = request.user.allocations.filter(
        is_active=True
    ).select_related(
        'bed',
        'bed__room',
        'bed__room__floor',
        'bed__room__floor__building'
    ).first()

    context = {
        'requests': requests,
        'room_type_choices': Room.RoomType.choices,
        'today': timezone.localdate(),
        'active_allocation': active_allocation,
    }

    return render(
        request,
        'residents/accommodation_request.html',
        context
    )




@login_required
def resident_rent_payments(request):
    if request.user.role != User.Role.RESIDENT:
        return redirect('auth')

    if not request.user.profile_completed:
        return redirect('complete_profile')

    fees = Fee.objects.filter(
        allocation__resident=request.user
    ).select_related(
        'allocation',
        'allocation__bed',
        'allocation__bed__room'
    ).prefetch_related(
        'payments'
    ).order_by('-period_start')
    rent_advances = RentAdvance.objects.filter(
                allocation__resident=request.user
            ).select_related(
                'allocation',
                'allocation__bed',
                'allocation__bed__room'
            ).order_by('-paid_on')



    
    context = {
        'fees': fees,
        'today': timezone.localdate(),
        'rent_advances': rent_advances,

    }

    return render(
        request,
        'residents/rent_payments.html',
        context
    )




@login_required
def resident_vacate_request(request):
    if request.user.role != User.Role.RESIDENT:
        return redirect('auth')
    if not request.user.profile_completed:
        return redirect('complete_profile')

    allocation = Allocation.objects.filter(
        resident=request.user,
        is_active=True
    ).select_related('bed', 'bed__room').first()

    if not allocation:
        messages.error(request, 'You do not have an active room allocation.')
        return redirect('resident_dashboard')

    existing_request = VacateRequest.objects.filter(
        allocation=allocation,
        status=VacateRequest.Status.PENDING
    ).first()

    if request.method == 'POST':
        if existing_request:
            messages.info(request, 'You already have a pending vacate request.')
            return redirect('resident_vacate_request')

        requested_date = parse_date(request.POST.get('requested_vacate_date', ''))
        reason = request.POST.get('reason', '').strip()

        if not requested_date:
            messages.error(request, 'Please select a valid vacate date.')
        elif requested_date < timezone.localdate():
            messages.error(request, 'Vacate date cannot be in the past.')
        else:
            vacate_request = VacateRequest(
                allocation=allocation,
                requested_vacate_date=requested_date,
                reason=reason
            )
            try:
                vacate_request.full_clean()
                vacate_request.save()
                notify_staff(
                    'New vacate request',
                    f'{request.user.full_name or request.user.username} requested to vacate on {requested_date:%d %b %Y}.',
                    '/wardens/vacate-requests/'
                )
                messages.success(request, 'Your vacate request has been sent to the Warden.')
                return redirect('resident_vacate_request')
            except ValidationError as error:
                messages.error(request, str(error))

    requests = VacateRequest.objects.filter(
        allocation__resident=request.user
    ).select_related('allocation', 'reviewed_by').order_by('-created_at')

    return render(request, 'residents/vacate_request.html', {
        'allocation': allocation,
        'existing_request': existing_request,
        'requests': requests,
        'today': timezone.localdate(),
    })


@login_required
def resident_my_room(request):
    if request.user.role != User.Role.RESIDENT:
        return redirect('auth')

    if not request.user.profile_completed:
        return redirect('complete_profile')

    # Current active room allocation
    allocation = Allocation.objects.filter(
        resident=request.user,
        is_active=True
    ).select_related(
        'bed',
        'bed__room',
        'bed__room__floor',
        'bed__room__floor__building'
    ).prefetch_related(
        'bed__room__facilities',
        'bed__room__beds'
    ).first()

    allocation_history = Allocation.objects.filter(
        resident=request.user,
        is_active=False
    ).select_related(
        'bed',
        'bed__room',
        'bed__room__floor',
        'bed__room__floor__building'
    ).order_by('-allocated_on')

    room_info = None

    if allocation:
        room = allocation.bed.room

        occupied_beds = room.beds.filter(
            allocations__is_active=True
        ).distinct().count()

        total_beds = room.beds.count()

        available_beds = max(
            total_beds - occupied_beds,
            0
        )

        room_info = {
            'building': room.floor.building.name,
            'floor': room.floor.floor_number,
            'room_type': room.get_room_type_display(),
            'capacity': room.capacity,
            'total_beds': total_beds,
            'occupied_beds': occupied_beds,
            'available_beds': available_beds,
            'facilities': room.facilities.all(),
        }

    stay_reservation = None
    if allocation:
        stay_reservation = Reservation.objects.filter(
            resident=request.user,
            status=Reservation.Status.CONFIRMED
        ).order_by('-check_in_date').first()

    context = {
        'allocation': allocation,
        'room_info': room_info,
        'allocation_history': allocation_history,
        'stay_reservation': stay_reservation,
    }

    return render(
        request,
        'residents/my_room.html',
        context
    )

@login_required
def resident_attendance(request):
    if request.user.role != User.Role.RESIDENT:
        return redirect('auth')
    if not request.user.profile_completed:
        return redirect('complete_profile')

    category_key = (
        f"{request.user.category.slug} {request.user.category.name}".lower()
        if request.user.category else ''
    )
    is_student = bool(request.user.category and request.user.category.attendance_enabled)
    records = Attendance.objects.filter(resident=request.user).order_by('-attendance_date') if is_student else Attendance.objects.none()
    present_count = records.filter(status=Attendance.Status.PRESENT).count()
    absent_count = records.filter(status=Attendance.Status.ABSENT).count()
    leave_count = records.filter(status=Attendance.Status.LEAVE).count()
    counted_days = present_count + absent_count
    attendance_percent = round((present_count / counted_days) * 100, 1) if counted_days else 0
    context = {
        'is_student': is_student,
        'records': records[:100],
        'present_count': present_count,
        'absent_count': absent_count,
        'leave_count': leave_count,
        'total_sessions': records.count(),
        'attendance_percent': attendance_percent,
    }
    return render(request, 'residents/attendance.html', context)


