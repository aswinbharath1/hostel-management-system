
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect
from django.contrib.auth import get_user_model
from django.shortcuts import get_object_or_404
from .models import Complaint
from notifications.models import Notification
from notifications.services import notify_staff


@login_required
def resident_complaints(request):
    if request.user.role != 'RESIDENT':
        return redirect('auth')

    if request.method == 'POST':
        facility = request.POST.get('facility', '').strip()
        title = request.POST.get('title', '').strip()
        description = request.POST.get('description', '').strip()

        valid_facilities = [
            choice[0] for choice in Complaint.Facility.choices
        ]

        if facility not in valid_facilities:
            messages.error(request, 'Please select a valid facility.')

        elif not title or not description:
            messages.error(
                request,
                'Please enter the complaint title and description.'
            )

        else:
            complaint = Complaint.objects.create(
                resident=request.user,
                facility=facility,
                title=title,
                description=description
            )
            notify_staff(
                'New resident complaint',
                f'{request.user.full_name or request.user.username} submitted: {complaint.title}',
                '/complaints/manage/'
            )

            messages.success(
                request,
                'Your complaint has been submitted successfully.'
            )

            return redirect('resident_complaints')

    complaints = Complaint.objects.filter(
        resident=request.user
    ).order_by('-created_at')

    context = {
        'complaints': complaints,
        'facilities': Complaint.Facility.choices,
    }

    return render(
        request,
        'complaints/resident_complaints.html',
        context
    )


@login_required
def manage_complaints(request):
    User = get_user_model()

    if request.user.role not in [User.Role.WARDEN, User.Role.ADMIN]:
        return redirect('auth')

    complaints = Complaint.objects.select_related(
        'resident', 'handled_by'
    ).all()

    search = request.GET.get('search', '').strip()
    status = request.GET.get('status', '').strip()

    if search:
        complaints = complaints.filter(
            title__icontains=search
        ) | complaints.filter(
            resident__full_name__icontains=search
        )

    valid_statuses = [
        choice[0] for choice in Complaint.Status.choices
    ]

    if status in valid_statuses:
        complaints = complaints.filter(status=status)

    context = {
        'complaints': complaints,
        'statuses': Complaint.Status.choices,
        'selected_status': status,
        'search': search,
    }

    return render(
        request,
        'complaints/manage_complaints.html',
        context
    )


@login_required
def update_complaint(request, complaint_id):
    User = get_user_model()

    if request.user.role not in [User.Role.WARDEN, User.Role.ADMIN]:
        return redirect('auth')

    if request.method != 'POST':
        return redirect('manage_complaints')

    complaint = get_object_or_404(
        Complaint,
        id=complaint_id
    )
    status = request.POST.get('status', '').strip()
    response = request.POST.get('response', '').strip()
    old_status = complaint.status
    old_response = complaint.response

    valid_statuses = [
        choice[0] for choice in Complaint.Status.choices
    ]

    if status not in valid_statuses:
        messages.error(request, 'Please select a valid status.')
        return redirect('manage_complaints')

    complaint.status = status
    complaint.response = response
    complaint.handled_by = request.user
    complaint.save()
    
    
    if old_status != complaint.status or old_response != complaint.response:

        message = (
            f"Your complaint '{complaint.title}' "
            f"status is now {complaint.get_status_display()}."
        )

        if old_response != complaint.response:
            message += f" Response: {complaint.response}"

        Notification.objects.create(
            recipient=complaint.resident,
            title='Complaint Update',
            message=message,
            link='/complaints/my-complaints/'
        )

    messages.success(
        request,
        'Complaint updated successfully.'
    )

    return redirect('manage_complaints')

