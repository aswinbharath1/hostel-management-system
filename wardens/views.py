from django.shortcuts import render, redirect
from django.urls import reverse
from django.contrib.auth.decorators import login_required
from django.contrib.auth import get_user_model
from django.shortcuts import render, redirect
from django.shortcuts import get_object_or_404
from properties.models import Room, Bed
from allocations.models import Allocation
from django.db.models import Q, Count
from django.core.paginator import Paginator
from django.contrib import messages
from django.db import IntegrityError, transaction
from django.utils import timezone
from django.utils.dateparse import parse_date
from django.core.exceptions import ValidationError
from django.views.decorators.http import require_POST
from django.db.models import Prefetch
from reservations.models import AccommodationRequest
from django.utils import timezone
from django.views.decorators.http import require_POST
from reservations.models import Reservation
from payments.models import RentAdvance
from residents.models import VacateRequest, Attendance
from payments.services import create_first_month_fee
from payments.models import Fee, Payment
from django.db.models import Sum
from decimal import Decimal
from payments.models import OnlinePaymentOrder
from payments.razorpay_service import create_razorpay_order
from decimal import  InvalidOperation
from django.views.decorators.http import require_POST
from django.db import transaction
from payments.razorpay_service import get_razorpay_client
from payments.services import record_verified_online_payment
from notifications.services import notify_resident
import json
import hmac
import hashlib
from django.http import HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.conf import settings




import logging

logger = logging.getLogger(__name__)





# Create your views here.
@login_required
def warden_dashboard(request):
    User = get_user_model()

    if request.user.role != User.Role.WARDEN:
        return redirect('auth')
    total_residents = User.objects.filter(is_active=True, role=User.Role.RESIDENT).count()
    total_rooms=Room.objects.count()
    occupied_beds =Allocation.objects.filter(is_active=True).count()

    available_beds= Bed.objects.count()
    resident_categories = (
        User.objects.filter(role=User.Role.RESIDENT)
        .values('category__name')
        .annotate(total=Count('id'))
        .order_by('category__name')
    )

    category_labels = [
        item['category__name'] or 'Other'
        for item in resident_categories
    ]

    category_counts = [
        item['total']
        for item in resident_categories
    ]

    
    context = {
        'total_residents': total_residents,
        'total_rooms': total_rooms,
        'occupied_beds': occupied_beds,
        'available_beds': available_beds,
        'bed_chart_data': {
                        'labels': ['Occupied Beds', 'Available Beds'],
                        'series': [occupied_beds, available_beds],
                    },
        'category_chart_data': {
                        'labels': category_labels,
                        'series': category_counts,
                    },
    }

    return render(request, 'wardens/dashboard.html', context)


@login_required
def resident_list(request):
    User = get_user_model()

    if request.user.role != User.Role.WARDEN:
        return redirect('auth')

    
    residents = User.objects.filter(
    role=User.Role.RESIDENT ).select_related('category').order_by('full_name', 'id')
    search_query = request.GET.get('search', '').strip()

    if search_query:
        residents = residents.filter(
            Q(full_name__icontains=search_query) |
            Q(email__icontains=search_query) |
            Q(phone_number__icontains=search_query)
        )

    # Allow only 10 or 15 records per page
    per_page = request.GET.get('per_page', '10')

    if per_page not in ['10', '15' , '25'  , '50']:
        per_page = '10'

    paginator = Paginator(residents, int(per_page))
    page_obj = paginator.get_page(request.GET.get('page'))

    context = {
        'residents': page_obj.object_list,
        'page_obj': page_obj,
        'search_query': search_query,
        'per_page': per_page,
        'total_residents': paginator.count,
    }

    return render(request, 'wardens/resident_list.html', context)

@login_required
def resident_detail(request, resident_id):
    User = get_user_model()

    if request.user.role != User.Role.WARDEN:
        return redirect('auth')

    resident = get_object_or_404(
        User,
        id=resident_id,
        role=User.Role.RESIDENT
    )
    category_details = resident.category_details or {}

    category_fields = []

    if resident.category:
        fields = resident.category.custom_fields.all()

        for field in fields:
            if field.field_key in category_details:
                category_fields.append({
                    'label': field.label,
                    'value': category_details[field.field_key],
                })

    active_allocation = resident.allocations.filter(
        is_active=True
    ).select_related(
        'bed',
        'bed__room',
        'bed__room__floor',
        'bed__room__floor__building'
    ).first()

    context = {
        'resident': resident,
        'active_allocation': active_allocation,
        'category_fields': category_fields,
    }

    return render(request, 'wardens/resident_detail.html', context)


@login_required
def allocation_list(request):
    User = get_user_model()

    if request.user.role != User.Role.WARDEN:
        return redirect('auth')

    allocations = Allocation.objects.filter(
        is_active=True
    ).select_related(
        'resident',
        'bed',
        'bed__room',
        'bed__room__floor',
        'bed__room__floor__building'
    ).order_by('-allocated_on')

    search_query = request.GET.get('search', '').strip()

    if search_query:
        allocations = allocations.filter(
            Q(resident__full_name__icontains=search_query) |
            Q(resident__email__icontains=search_query) |
            Q(bed__room__room_number__icontains=search_query) |
            Q(bed__bed_number__icontains=search_query)
        )

    per_page = request.GET.get('per_page', '10')

    if per_page not in ['10', '15', '25', '50']:
        per_page = '10'

    paginator = Paginator(allocations, int(per_page))
    page_obj = paginator.get_page(request.GET.get('page'))

    context = {
        'allocations': page_obj.object_list,
        'page_obj': page_obj,
        'search_query': search_query,
        'per_page': per_page,
        'total_allocations': paginator.count,
    }

    return render(request, 'wardens/allocation_list.html', context)


@login_required
def allocate_bed(request):
    User = get_user_model()

    if request.user.role != User.Role.WARDEN:
        return redirect('auth')

    residents = User.objects.filter(
        role=User.Role.RESIDENT,
        is_active=True
    ).exclude(
        allocations__is_active=True
    ).order_by('full_name')

    available_beds = Bed.objects.exclude(
        allocations__is_active=True
    ).select_related(
        'room',
        'room__floor',
        'room__floor__building'
    )

    if request.method == 'POST':
        resident_id = request.POST.get('resident')
        bed_id = request.POST.get('bed')
        payment_method = request.POST.get('payment_method')

        resident = get_object_or_404(residents, id=resident_id)
        bed = get_object_or_404(available_beds, id=bed_id)

        if payment_method not in [
            'CASH', 'UPI', 'BANK_TRANSFER'
        ]:
            messages.error(request, 'Select a valid payment method.')
        else:
            try:
                with transaction.atomic():
                    allocation = Allocation(
                        resident=resident,
                        bed=bed,
                        is_active=True
                    )
                    allocation.full_clean()
                    allocation.save()
                    RentAdvance.objects.create(
                        allocation=allocation,
                        amount=bed.monthly_rent,
                        payment_method=payment_method,
                        received_by=request.user,
                        is_paid=True,
                        paid_at=timezone.now()
                    )
                    create_first_month_fee(allocation)

                notify_resident(
                    resident,
                    'Room allocation confirmed',
                    f'You have been allocated room {bed.room.room_number}. Your stay is now active.',
                    '/residents/my-room/'
                )

                messages.success(
                    request,
                    f'{resident.full_name or resident.username} '
                    f'has been allocated successfully. '
                    f'Advance of ₹{bed.monthly_rent} recorded.'
                )

                return redirect('warden_allocation_list')

            except (ValidationError, IntegrityError):
                messages.error(
                    request,
                    'Allocation failed. The resident or bed may already be allocated.'
                )

    context = {
        'residents': residents,
        'available_beds': available_beds,
        'unallocated_residents_count': residents.count(),
        'available_beds_count': available_beds.count(),
    }

    return render(
        request,
        'wardens/allocate_bed.html',
        context
    )


@login_required
def vacate_bed(request, allocation_id):
    User = get_user_model()

    if request.user.role != User.Role.WARDEN:
        return redirect('auth')

    allocation = get_object_or_404(
        Allocation.objects.select_related('resident', 'bed', 'bed__room'),
        id=allocation_id,
        is_active=True
    )
    advance = RentAdvance.objects.filter(
        allocation=allocation,
        is_paid=True
    ).first()
    fees = Fee.objects.filter(allocation=allocation).order_by('period_start')
    outstanding_rent = sum(
        (fee.balance for fee in fees),
        Decimal('0.00')
    )
    advance_remaining = advance.remaining_amount if advance else Decimal('0.00')

    if request.method == 'POST':
        choice = request.POST.get('settlement_choice')
        refund_confirmed = request.POST.get('refund_confirmed') == 'yes'
        refund_method = request.POST.get('refund_method', '').strip()
        valid_choices = [
            RentAdvance.SettlementChoice.REFUND,
            RentAdvance.SettlementChoice.DEDUCT_REFUND,
            RentAdvance.SettlementChoice.ADJUSTMENT,
        ]

        if not advance:
            messages.error(request, 'No paid advance was found for this allocation. Please review the advance record before vacating.')
        elif choice not in valid_choices:
            messages.error(request, 'Please select a valid advance settlement option.')
        elif choice == RentAdvance.SettlementChoice.REFUND and not refund_confirmed:
            messages.error(request, 'Confirm that the advance has actually been refunded before completing vacating.')
        elif choice == RentAdvance.SettlementChoice.REFUND and refund_method not in ['CASH', 'UPI', 'BANK_TRANSFER']:
            messages.error(request, 'Select the refund method.')
        elif choice == RentAdvance.SettlementChoice.ADJUSTMENT and advance_remaining > outstanding_rent:
            messages.error(request, 'The advance is greater than the outstanding rent. Choose “Deduct rent and refund balance” to settle the remainder.')
        elif choice == RentAdvance.SettlementChoice.DEDUCT_REFUND and (advance_remaining - min(advance_remaining, outstanding_rent) > 0 and (not refund_confirmed or refund_method not in ['CASH', 'UPI', 'BANK_TRANSFER'])):
            messages.error(request, 'Confirm the actual refund and select its method for the remaining advance.')
        else:
            try:
                with transaction.atomic():
                    locked_allocation = Allocation.objects.select_for_update().get(
                        id=allocation_id,
                        is_active=True
                    )
                    locked_advance = RentAdvance.objects.select_for_update().get(
                        allocation=locked_allocation,
                        is_paid=True
                    )
                    remaining = locked_advance.remaining_amount
                    locked_fees = list(
                        Fee.objects.select_for_update()
                        .filter(allocation=locked_allocation)
                        .order_by('period_start')
                    )
                    rent_due = sum((fee.balance for fee in locked_fees), Decimal('0.00'))
                    adjusted = Decimal('0.00')

                    if choice in [
                        RentAdvance.SettlementChoice.DEDUCT_REFUND,
                        RentAdvance.SettlementChoice.ADJUSTMENT,
                    ]:
                        adjusted = min(remaining, rent_due)
                        amount_to_apply = adjusted
                        for fee in locked_fees:
                            if amount_to_apply <= 0:
                                break
                            fee_balance = fee.balance
                            if fee_balance <= 0:
                                continue
                            payment_amount = min(amount_to_apply, fee_balance)
                            Payment.objects.create(
                                fee=fee,
                                amount=payment_amount,
                                payment_method=Payment.PaymentMethod.ADVANCE_ADJUSTMENT,
                                received_by=request.user,
                                notes=f'Adjusted from rent advance #{locked_advance.id} during vacating.'
                            )
                            amount_to_apply -= payment_amount
                        locked_advance.adjusted_amount += adjusted

                    refund_amount = remaining - adjusted
                    if choice == RentAdvance.SettlementChoice.REFUND:
                        refund_amount = remaining
                    if choice == RentAdvance.SettlementChoice.ADJUSTMENT and refund_amount != 0:
                        raise ValidationError('The advance cannot be fully adjusted against the outstanding rent.')

                    if refund_amount > 0:
                        if not refund_confirmed:
                            raise ValidationError('Confirm that the refund has actually been transferred.')
                        locked_advance.refunded_amount += refund_amount
                        locked_advance.notes = (
                            (locked_advance.notes + '\n') if locked_advance.notes else ''
                        ) + f'Refund of ₹{refund_amount} recorded as {refund_method} on {timezone.localdate()}.'

                    locked_advance.settlement_choice = choice
                    locked_advance.settled_on = (
                        timezone.localdate()
                        if locked_advance.remaining_amount == 0
                        else None
                    )
                    locked_advance.received_by = locked_advance.received_by or request.user
                    locked_advance.save(update_fields=[
                        'adjusted_amount', 'refunded_amount', 'settlement_choice',
                        'settled_on', 'notes', 'received_by'
                    ])

                    locked_allocation.is_active = False
                    locked_allocation.vacated_on = timezone.localdate()
                    locked_allocation.save(update_fields=['is_active', 'vacated_on'])

                resident_name = allocation.resident.full_name or allocation.resident.username
                messages.success(request, f'{resident_name} vacated successfully. Advance adjustment: ₹{adjusted:.2f}; refund recorded: ₹{refund_amount:.2f}.')
                return redirect('warden_allocation_list')

            except (ValidationError, IntegrityError, RentAdvance.DoesNotExist) as error:
                messages.error(request, str(error) or 'Unable to complete the settlement. Please refresh and try again.')

    context = {
        'allocation': allocation,
        'advance': advance,
        'advance_remaining': advance_remaining,
        'outstanding_rent': outstanding_rent,
        'refund_methods': [
            ('CASH', 'Cash'),
            ('UPI', 'UPI'),
            ('BANK_TRANSFER', 'Bank Transfer'),
        ],
        'settlement_choices': RentAdvance.SettlementChoice.choices,
    }
    return render(request, 'wardens/vacate_bed.html', context)


@login_required
def vacate_request_list(request):
    User = get_user_model()
    if request.user.role != User.Role.WARDEN:
        return redirect('auth')
    vacate_requests = VacateRequest.objects.select_related(
        'allocation', 'allocation__resident', 'allocation__bed',
        'allocation__bed__room', 'reviewed_by'
    ).order_by('status', '-created_at')
    return render(request, 'wardens/vacate_requests.html', {
        'vacate_requests': vacate_requests,
    })


@login_required
@require_POST
def review_vacate_request(request, request_id):
    User = get_user_model()
    if request.user.role != User.Role.WARDEN:
        return redirect('auth')
    vacate_request = get_object_or_404(
        VacateRequest.objects.select_related('allocation'),
        id=request_id,
        status=VacateRequest.Status.PENDING
    )
    action = request.POST.get('action')
    if action == 'approve':
        vacate_request.status = VacateRequest.Status.APPROVED
        message = 'Vacate request approved. Complete the advance settlement from Room Allocation.'
    elif action == 'reject':
        vacate_request.status = VacateRequest.Status.REJECTED
        message = 'Vacate request rejected.'
    else:
        messages.error(request, 'Invalid action.')
        return redirect('warden_vacate_requests')
    vacate_request.reviewed_by = request.user
    vacate_request.reviewed_at = timezone.now()
    vacate_request.save(update_fields=['status', 'reviewed_by', 'reviewed_at'])
    notify_resident(
        vacate_request.allocation.resident,
        f'Vacate request {vacate_request.get_status_display().lower()}',
        message,
        '/residents/vacate-request/'
    )
    messages.success(request, message)
    return redirect('warden_vacate_requests')



@login_required
def room_list(request):
    User = get_user_model()

    if request.user.role != User.Role.WARDEN:
        return redirect('auth')

    rooms = Room.objects.select_related(
        'floor',
        'floor__building'
    ).annotate(
        total_beds=Count('beds', distinct=True),
        occupied_beds=Count(
            'beds__allocations',
            filter=Q(beds__allocations__is_active=True),
            distinct=True
        )
    ).order_by(
        'floor__building__name',
        'floor__floor_number',
        'room_number',
    )

    search_query = request.GET.get('search', '').strip()

    if search_query:
        rooms = rooms.filter(
            Q(room_number__icontains=search_query) |
            Q(floor__building__name__icontains=search_query)
        )

    per_page = request.GET.get('per_page', '10')

    if per_page not in ['10', '15', '25', '50']:
        per_page = '10'

    paginator = Paginator(rooms, int(per_page))
    page_obj = paginator.get_page(request.GET.get('page'))
    for room in page_obj.object_list:
        room.available_beds = room.total_beds - room.occupied_beds
    context = {
        'rooms': page_obj.object_list,
        'page_obj': page_obj,
        'search_query': search_query,
        'per_page': per_page,
        'total_rooms': paginator.count,
    }

    return render(request, 'wardens/room_list.html', context)




@login_required
def room_detail(request, room_id):
    User = get_user_model()

    if request.user.role != User.Role.WARDEN:
        return redirect('auth')

    active_allocations = Allocation.objects.filter(
        is_active=True
    ).select_related('resident')

    room = get_object_or_404(
        Room.objects.select_related(
            'floor',
            'floor__building'
        ).prefetch_related(
            'facilities',
            Prefetch(
                'beds',
                queryset=Bed.objects.prefetch_related(
                    Prefetch(
                        'allocations',
                        queryset=active_allocations,
                        to_attr='active_allocations'
                    )
                )
            )
        ),
        id=room_id
    )

    beds = room.beds.all()
    total_beds = len(beds)

    occupied_beds = sum(
        1 for bed in beds if bed.active_allocations
    )

    available_beds = total_beds - occupied_beds

    context = {
        'room': room,
        'beds': beds,
        'total_beds': total_beds,
        'occupied_beds': occupied_beds,
        'available_beds': available_beds,
    }

    return render(request, 'wardens/room_detail.html', context)




@login_required
def accommodation_request_list(request):
    User = get_user_model()

    if request.user.role != User.Role.WARDEN:
        return redirect('auth')

    pending_requests = AccommodationRequest.objects.filter(
        status=AccommodationRequest.Status.PENDING
    ).select_related(
        'resident',
        'resident__category'
    ).order_by('-created_at')

    context = {
        'pending_requests': pending_requests,
        'total_pending': pending_requests.count(),
    }

    return render(
        request,
        'wardens/accommodation_requests.html',
        context
    )


@login_required
def accommodation_request_detail(request, request_id):
    User = get_user_model()

    if request.user.role != User.Role.WARDEN:
        return redirect('auth')

    accommodation_request = get_object_or_404(
        AccommodationRequest.objects.select_related(
            'resident',
            'resident__category',
            'reviewed_by'
        ),
        id=request_id
    )

    return render(
        request,
        'wardens/accommodation_request_detail.html',
        {
            'accommodation_request': accommodation_request,
        }
    )



@login_required
@require_POST
def review_accommodation_request(request, request_id):
    User = get_user_model()

    if request.user.role != User.Role.WARDEN:
        return redirect('auth')

    accommodation_request = get_object_or_404(
        AccommodationRequest,
        id=request_id
    )

    if accommodation_request.status != AccommodationRequest.Status.PENDING:
        messages.error(request, 'This request has already been reviewed.')
        return redirect(
            'warden_accommodation_request_detail',
            request_id=request_id
        )

    action = request.POST.get('action')

    if action == 'reject':
        accommodation_request.status = AccommodationRequest.Status.REJECTED
        accommodation_request.reviewed_by = request.user
        accommodation_request.reviewed_at = timezone.now()
        accommodation_request.save(update_fields=[
            'status', 'reviewed_by', 'reviewed_at', 'updated_at'
        ])

        messages.success(request, 'Accommodation request rejected.')

    elif action == 'approve':
        try:
            with transaction.atomic():
                # Total beds available for this room type.
                total_beds = Room.objects.filter(
                    room_type=accommodation_request.preferred_room_type
                ).aggregate(
                    total=Count('beds')
                )['total'] or 0

                # Find reservations that overlap the requested dates.
                overlapping_reservations = Reservation.objects.filter(
                    preferred_room_type=accommodation_request.preferred_room_type,
                    status=Reservation.Status.CONFIRMED,
                    check_in_date__lt=accommodation_request.expected_check_out,
                    expected_check_out__gt=accommodation_request.requested_check_in,
                )

                reserved_resident_ids = list(
                    overlapping_reservations.values_list(
                        'resident_id', flat=True
                    )
                )

                reserved_count = overlapping_reservations.count()

                # Count currently allocated residents who are not
                # already counted through an overlapping reservation.
                occupied_count = Allocation.objects.filter(
                    is_active=True,
                    bed__room__room_type=accommodation_request.preferred_room_type
                ).exclude(
                    resident_id__in=reserved_resident_ids
                ).count()

                available_capacity = total_beds - reserved_count - occupied_count

                if available_capacity <= 0:
                    messages.error(
                        request,
                        'No capacity is available for this room type during the requested dates.'
                    )
                    return redirect(
                        'warden_accommodation_request_detail',
                        request_id=request_id
                    )

                reservation = Reservation(
                    request=accommodation_request,
                    resident=accommodation_request.resident,
                    preferred_room_type=accommodation_request.preferred_room_type,
                    check_in_date=accommodation_request.requested_check_in,
                    expected_check_out=accommodation_request.expected_check_out,
                    created_by=request.user,
                )

                reservation.full_clean()
                reservation.save()

                accommodation_request.status = AccommodationRequest.Status.APPROVED
                accommodation_request.reviewed_by = request.user
                accommodation_request.reviewed_at = timezone.now()
                accommodation_request.save(update_fields=[
                    'status', 'reviewed_by', 'reviewed_at', 'updated_at'
                ])

            messages.success(
                request,
                'Request approved and reservation created successfully.'
            )

        except (ValidationError, IntegrityError) as error:
            messages.error(
                request,
                'Could not create the reservation. Please check the request and try again.'
            )

    else:
        messages.error(request, 'Invalid action.')

    if accommodation_request.status in (
        AccommodationRequest.Status.APPROVED,
        AccommodationRequest.Status.REJECTED,
    ):
        outcome = accommodation_request.get_status_display().lower()
        notify_resident(
            accommodation_request.resident,
            f'Accommodation request {outcome}',
            f'Your accommodation request was {outcome}.',
            '/residents/accommodation-request/'
        )

    return redirect(
        'warden_accommodation_request_detail',
        request_id=request_id
    )


@login_required
def generate_bills(request):
    User = get_user_model()

    if request.user.role != User.Role.WARDEN:
        return redirect('auth')

    active_allocations = Allocation.objects.filter(
        is_active=True,
        allocated_on__lte=timezone.localdate()
    ).select_related(
        'resident', 'bed', 'bed__room'
    ).order_by('resident__full_name', 'resident__username')

    if request.method == 'POST':
        month_value = request.POST.get('billing_month', '').strip()
        selected_ids = request.POST.getlist('allocation_ids')
        due_date_value = request.POST.get('due_date', '').strip()

        try:
            if not month_value:
                raise ValueError('Choose a billing month.')

            year_text, month_text = month_value.split('-', 1)
            year, month = int(year_text), int(month_text)
            if month < 1 or month > 12 or year < 2000 or year > 2100:
                raise ValueError('Choose a valid billing month.')

            from calendar import monthrange
            from datetime import date

            period_start = date(year, month, 1)
            period_end = date(year, month, monthrange(year, month)[1])

            if due_date_value:
                due_date = parse_date(due_date_value)
                if not due_date:
                    raise ValueError('Enter a valid due date.')
            elif month == 12:
                due_date = date(year + 1, 1, 5)
            else:
                due_date = date(year, month + 1, 5)

            if not selected_ids:
                raise ValueError('Select at least one currently allocated resident.')

            allocations = active_allocations.filter(
                id__in=selected_ids,
                allocated_on__lte=period_end
            )
            if allocations.count() != len(set(selected_ids)):
                raise ValueError(
                    'One or more selected allocations are no longer active '
                    'or did not yet exist during this billing period.'
                )

            created_count = 0
            skipped_count = 0

            with transaction.atomic():
                locked_allocations = Allocation.objects.select_for_update().filter(
                    is_active=True,
                    id__in=selected_ids,
                    allocated_on__lte=period_end
                ).select_related('bed')
                for allocation in locked_allocations:
                    fee, created = Fee.objects.get_or_create(
                        allocation=allocation,
                        period_start=period_start,
                        defaults={
                            'period_end': period_end,
                            'amount': allocation.bed.monthly_rent,
                            'due_date': due_date,
                        }
                    )
                    if created:
                        created_count += 1
                        notify_resident(
                            allocation.resident,
                            'Rent bill available',
                            f'Your rent bill for {period_start:%B %Y} is available. Amount: ₹{fee.amount}.',
                            '/residents/rent-payments/'
                        )
                    else:
                        skipped_count += 1

            if created_count:
                messages.success(
                    request,
                    f'Generated {created_count} bill(s).'
                )
            if skipped_count:
                messages.info(
                    request,
                    f'Skipped {skipped_count} existing bill(s) to prevent duplicates; their payments were preserved.'
                )
            return redirect('warden_payment_list')

        except (ValueError, TypeError, OverflowError) as error:
            messages.error(request, str(error))

    return render(
        request,
        'wardens/generate_bills.html',
        {'allocations': active_allocations}
    )


@login_required
def payment_list(request):
    User = get_user_model()

    if request.user.role != User.Role.WARDEN:
        return redirect('auth')

    fees = Fee.objects.select_related(
        'allocation',
        'allocation__resident',
        'allocation__bed',
        'allocation__bed__room'
    ).order_by('-period_start')

    total_billed = fees.aggregate(
        total=Sum('amount')
    )['total'] or Decimal('0.00')

    total_collected = Payment.objects.aggregate(
        total=Sum('amount')
    )['total'] or Decimal('0.00')

    total_outstanding = total_billed - total_collected

    context = {
        'fees': fees,
        'total_billed': total_billed,
        'total_collected': total_collected,
        'total_outstanding': total_outstanding,
        'pending_count': sum(1 for fee in fees if fee.balance > 0),
    }

    return render(
        request,
        'wardens/payment_list.html',
        context
    )



from decimal import Decimal, InvalidOperation

@login_required
def record_payment(request, fee_id):
    User = get_user_model()

    if request.user.role != User.Role.WARDEN:
        return redirect('auth')

    if request.method == 'POST':
        try:
            with transaction.atomic():
                fee = get_object_or_404(
                    Fee.objects.select_for_update(),
                    id=fee_id
                )

                amount = Decimal(request.POST.get('amount', '0'))
                payment_method = request.POST.get('payment_method')

                transaction_ref = request.POST.get(
                    'transaction_ref', ''
                ).strip()

                notes = request.POST.get('notes', '').strip()

                if amount <= 0:
                    raise ValueError('Enter a valid payment amount.')

                if amount > fee.balance:
                    raise ValueError(
                        f'Payment cannot exceed the outstanding balance of ₹{fee.balance}.'
                    )

                allowed_payment_methods = [
                    Payment.PaymentMethod.CASH,
                    Payment.PaymentMethod.UPI,
                    Payment.PaymentMethod.BANK_TRANSFER,
                    Payment.PaymentMethod.CARD,
                ]
                if payment_method not in allowed_payment_methods:
                    raise ValueError('Select a valid payment method.')

                if transaction_ref and Payment.objects.filter(
                    transaction_ref=transaction_ref
                ).exists():
                    raise ValueError('This transaction reference has already been recorded.')

                if OnlinePaymentOrder.objects.filter(
                    fee=fee,
                    status=OnlinePaymentOrder.Status.CREATED
                ).exists():
                    raise ValueError(
                        'This fee has a pending online payment order. Ask the resident to complete it before recording another payment.'
                    )

                Payment.objects.create(
                    fee=fee,
                    amount=amount,
                    payment_method=payment_method,
                    transaction_ref=transaction_ref,
                    received_by=request.user,
                    notes=notes
                )

            notify_resident(
                fee.allocation.resident,
                'Rent payment received',
                f'Payment of ₹{amount} was recorded for {fee.period_start:%B %Y}. Outstanding balance: ₹{fee.balance}.',
                '/residents/rent-payments/'
            )
            messages.success(request, 'Payment recorded successfully.')
            return redirect('warden_payment_list')

        except (ValueError, InvalidOperation) as error:
            messages.error(request, str(error))

    fee = get_object_or_404(
        Fee.objects.select_related(
            'allocation__resident',
            'allocation__bed',
            'allocation__bed__room'
        ),
        id=fee_id
    )

    context = {
        'fee': fee,
        'payment_methods': [
            choice for choice in Payment.PaymentMethod.choices
            if choice[0] != Payment.PaymentMethod.ADVANCE_ADJUSTMENT
        ],
    }

    return render(request, 'wardens/record_payment.html', context)



from django.conf import settings

@login_required
def create_payment_order(request, fee_id):
    User = get_user_model()

    if request.user.role != User.Role.RESIDENT:
        return redirect('auth')

    fee = get_object_or_404(
        Fee.objects.select_related('allocation__resident'),
        id=fee_id,
        allocation__resident=request.user
    )

    if request.method == 'POST':
        try:
            with transaction.atomic():
                # Serialize order creation for this fee. This prevents concurrent
                # requests from creating multiple payable gateway orders.
                fee = get_object_or_404(
                    Fee.objects.select_for_update().select_related('allocation__resident'),
                    id=fee_id,
                    allocation__resident=request.user
                )

                if fee.balance <= 0:
                    raise ValueError('This rent bill is already paid.')

                active_order = OnlinePaymentOrder.objects.select_for_update().filter(
                    fee=fee,
                    status=OnlinePaymentOrder.Status.CREATED
                ).first()

                if active_order:
                    # Reuse the pending order rather than allowing multiple
                    # payments against the same outstanding balance.
                    order_id = active_order.razorpay_order_id
                    amount = active_order.amount
                    order_amount = int(amount * 100)
                else:
                    payment_type = request.POST.get('payment_type')

                    if payment_type == 'FULL':
                        amount = fee.balance
                    elif payment_type == 'PARTIAL':
                        amount = Decimal(request.POST.get('amount', '0'))
                    else:
                        raise ValueError('Select a valid payment type.')

                    amount = amount.quantize(Decimal('0.01'))

                    if amount <= 0:
                        raise ValueError('Enter a valid payment amount.')

                    if amount > fee.balance:
                        raise ValueError(
                            'Payment cannot exceed the outstanding balance.'
                        )

                    gateway_order = create_razorpay_order(amount, fee.id)
                    OnlinePaymentOrder.objects.create(
                        fee=fee,
                        amount=amount,
                        razorpay_order_id=gateway_order['id']
                    )
                    order_id = gateway_order['id']
                    order_amount = gateway_order['amount']

                context = {
                    'fee': fee,
                    'order_id': order_id,
                    'amount': amount,
                    'order_amount': order_amount,
                    'key_id': settings.RAZORPAY_KEY_ID,
                }
                return render(
                    request,
                    'residents/payment_checkout.html',
                    context
                )

        except (ValueError, InvalidOperation, IntegrityError) as error:
            messages.error(request, str(error) or 'Unable to create a payment order. Please retry.')

    return render(
        request,
        'residents/create_payment.html',
        {'fee': fee}
    )

@login_required
@require_POST
def verify_razorpay_payment(request):
    User = get_user_model()

    if request.user.role != User.Role.RESIDENT:
        return redirect('auth')

    razorpay_order_id = request.POST.get('razorpay_order_id')
    razorpay_payment_id = request.POST.get('razorpay_payment_id')
    razorpay_signature = request.POST.get('razorpay_signature')

    if not all([
        razorpay_order_id,
        razorpay_payment_id,
        razorpay_signature
    ]):
        messages.error(request, 'Payment verification details are missing.')
        return redirect('resident_dashboard')

    client = get_razorpay_client()
    fee_id = None

    try:
        with transaction.atomic():
            online_order = get_object_or_404(
                OnlinePaymentOrder.objects.select_for_update(),
                razorpay_order_id=razorpay_order_id,
                fee__allocation__resident=request.user
            )
            fee_id = online_order.fee_id

            if online_order.status == OnlinePaymentOrder.Status.PAID:
                payment = get_object_or_404(
                    Payment,
                    transaction_ref=online_order.razorpay_payment_id,
                    fee__allocation__resident=request.user
                )

                messages.info(
                    request,
                    'This payment has already been recorded.'
                )

                return redirect(
                    'payment_receipt',
                    payment_id=payment.id
                )

            if online_order.status != OnlinePaymentOrder.Status.CREATED:
                raise ValueError('This payment order is no longer active.')

            # Verify Razorpay's checkout signature.
            client.utility.verify_payment_signature({
                'razorpay_order_id': razorpay_order_id,
                'razorpay_payment_id': razorpay_payment_id,
                'razorpay_signature': razorpay_signature,
            })

            # Confirm the payment is captured and belongs to this order.
            razorpay_payment = client.payment.fetch(razorpay_payment_id)

            if razorpay_payment['order_id'] != razorpay_order_id:
                raise ValueError('Payment does not match this order.')

            if razorpay_payment['status'] != 'captured':
                raise ValueError('Payment has not been captured yet.')

            expected_amount = int(online_order.amount * 100)

            if razorpay_payment['amount'] != expected_amount:
                raise ValueError('Payment amount does not match the rent bill.')

            if razorpay_payment['currency'] != 'INR':
                raise ValueError('Invalid payment currency.')

            method_mapping = {
                'upi': Payment.PaymentMethod.UPI,
                'card': Payment.PaymentMethod.CARD,
                'netbanking': Payment.PaymentMethod.BANK_TRANSFER,
            }

            payment_method = method_mapping.get(
                razorpay_payment['method']
            )

            if not payment_method:
                raise ValueError('This payment method is not supported yet.')

            record_verified_online_payment(
                razorpay_order_id=razorpay_order_id,
                razorpay_payment_id=razorpay_payment_id,
                payment_method=payment_method
            )

            online_order.status = OnlinePaymentOrder.Status.PAID
            online_order.save(update_fields=['status'])

        payment = Payment.objects.get(
            transaction_ref=razorpay_payment_id
        )

        messages.success(
            request,
            'Payment verified and recorded successfully.'
        )

        return redirect(
            'resident_payment_receipt',
            payment_id=payment.id
        )

    except Exception:
        messages.error(
            request,
            'Payment verification failed. If money was deducted, please contact the Warden.'
        )

        if fee_id:
            return redirect(
                'resident_create_payment_order',
                fee_id=fee_id
            )

        return redirect('resident_dashboard')


@login_required
@require_POST
def check_in_resident(request, allocation_id):
    User = get_user_model()

    if request.user.role != User.Role.WARDEN:
        return redirect('auth')

    allocation = get_object_or_404(
        Allocation,
        id=allocation_id,
        is_active=True
    )

    if allocation.checked_in_at:
        messages.warning(request, "Resident has already checked in.")
        return redirect('warden_allocation_list')

    allocation.checked_in_at = timezone.now()
    allocation.save(update_fields=['checked_in_at'])

    messages.success(request, "Resident checked in successfully.")
    return redirect('warden_allocation_list')

@login_required
def allocation_history(request):
    User = get_user_model()

    if request.user.role != User.Role.WARDEN:
        return redirect('auth')

    allocations = Allocation.objects.filter(
        is_active=False
    ).select_related(
        'resident',
        'bed',
        'bed__room',
        'bed__room__floor',
        'bed__room__floor__building'
    ).order_by('-vacated_on', '-allocated_on')

    search_query = request.GET.get('search', '').strip()

    if search_query:
        allocations = allocations.filter(
            Q(resident__full_name__icontains=search_query) |
            Q(resident__email__icontains=search_query) |
            Q(bed__room__room_number__icontains=search_query) |
            Q(bed__bed_number__icontains=search_query)
        )

    per_page = request.GET.get('per_page', '10')

    if per_page not in ['10', '15', '25', '50']:
        per_page = '10'

    paginator = Paginator(allocations, int(per_page))
    page_obj = paginator.get_page(request.GET.get('page'))
    today = timezone.localdate()

    for allocation in page_obj.object_list:
        if allocation.vacated_on and allocation.allocated_on:
            allocation.stay_duration = (
                allocation.vacated_on - allocation.allocated_on
            ).days
        else:
            allocation.stay_duration = (
                today - allocation.allocated_on
            ).days

    context = {
        'allocations': page_obj.object_list,
        'page_obj': page_obj,
        'search_query': search_query,
        'per_page': per_page,
        'total_allocations': paginator.count,
    }

    return render(
        request,
        'wardens/allocation_history.html',
        context
    )



@login_required
def attendance_register(request):
    User = get_user_model()
    if request.user.role != User.Role.WARDEN:
        return redirect('auth')

    selected_date = timezone.localdate()
    raw_date = request.GET.get('date') or request.POST.get('attendance_date')
    if raw_date:
        parsed_date = parse_date(raw_date)
        if parsed_date:
            selected_date = parsed_date

    today = timezone.localdate()
    if selected_date > today:
        selected_date = today
        messages.warning(request, 'Attendance cannot be marked for a future date.')
        if request.method == 'POST':
            return redirect(f"{reverse('warden_attendance')}?date={today.isoformat()}")

    search_query = (request.POST.get('search') if request.method == 'POST' else request.GET.get('search', '')).strip()
    category_id = ((request.POST.get('category') or '') if request.method == 'POST' else (request.GET.get('category') or '')).strip()
    enabled_categories = User._meta.get_field('category').remote_field.model.objects.filter(
        is_active=True, attendance_enabled=True
    ).order_by('name')
    students = User.objects.filter(
        role=User.Role.RESIDENT,
        is_active=True,
        category__attendance_enabled=True
    ).select_related('category').order_by('full_name', 'username')

    if category_id:
        students = students.filter(category_id=category_id)

    if search_query:
        students = students.filter(
            Q(full_name__icontains=search_query) |
            Q(username__icontains=search_query) |
            Q(email__icontains=search_query)
        )

    if request.method == 'POST':
        valid_statuses = dict(Attendance.Status.choices)
        saved_count = 0
        try:
            with transaction.atomic():
                for student in students:
                    status = request.POST.get(f'attendance_{student.id}', '').strip()
                    if status not in valid_statuses:
                        continue
                    record, created = Attendance.objects.update_or_create(
                        resident=student,
                        attendance_date=selected_date,
                        defaults={'status': status, 'marked_by': request.user}
                    )
                    saved_count += 1
            if saved_count:
                messages.success(request, f'Attendance saved for {saved_count} student(s) on {selected_date:%d %b %Y}.')
            else:
                messages.warning(request, 'Choose an attendance status for at least one student.')
        except (IntegrityError, ValidationError):
            messages.error(request, 'Attendance could not be saved. Check the selected date and attendance values, then retry.')
        return redirect(f"{reverse('warden_attendance')}?date={selected_date.isoformat()}")

    active_allocations = Allocation.objects.filter(
        is_active=True,
        resident__in=students
    ).select_related('bed', 'bed__room', 'bed__room__floor', 'bed__room__floor__building')
    allocation_by_resident = {allocation.resident_id: allocation for allocation in active_allocations}
    records = Attendance.objects.filter(
        attendance_date=selected_date,
        resident__in=students
    ).select_related('resident')
    attendance_by_resident = {record.resident_id: record for record in records}
    for student in students:
        student.attendance_record = attendance_by_resident.get(student.id)
        student.active_allocation = allocation_by_resident.get(student.id)

    status_counts = {
        status: records.filter(status=status).count()
        for status, label in Attendance.Status.choices
    }
    context = {
        'students': students,
        'search_query': search_query,
        'category_id': category_id,
        'enabled_categories': enabled_categories,
        'selected_date': selected_date,
        'today': timezone.localdate(),
        'status_counts': status_counts,
        'marked_count': records.count(),
        'student_count': students.count(),
        'status_choices': Attendance.Status.choices,
    }
    return render(request, 'wardens/attendance.html', context)
