from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from django.views.decorators.http import require_POST

from .forms import ResidentVisitorRequestForm
from .models import Visitor
from notifications.services import notify_staff, notify_resident

User = get_user_model()


def staff_access_required(user):
    return user.is_authenticated and user.role in (
        User.Role.WARDEN,
        User.Role.ADMIN,
    )


@login_required
def visitor_list(request):
    if not staff_access_required(request.user):
        return redirect('auth')

    visitors = Visitor.objects.select_related(
        'resident', 'approved_by', 'recorded_by'
    ).order_by('-created_at')

    context = {
        'visitors': visitors,
        'pending_visitors': visitors.filter(status=Visitor.Status.PENDING),
        'approved_visitors': visitors.filter(status=Visitor.Status.APPROVED),
        'active_visitors': visitors.filter(status=Visitor.Status.CHECKED_IN),
    }
    return render(request, 'stays/visitor_list.html', context)


@login_required
@require_POST
def visitor_review(request, visitor_id, decision):
    if not staff_access_required(request.user):
        return redirect('auth')
    if decision not in ('approve', 'reject'):
        return redirect('stays:visitor_list')

    visitor = get_object_or_404(Visitor, id=visitor_id, status=Visitor.Status.PENDING)
    visitor.status = Visitor.Status.APPROVED if decision == 'approve' else Visitor.Status.REJECTED
    visitor.approved_by = request.user
    visitor.reviewed_at = timezone.now()
    visitor.approval_note = request.POST.get('approval_note', '').strip()[:255]
    visitor.save(update_fields=['status', 'approved_by', 'reviewed_at', 'approval_note'])

    outcome = 'approved' if decision == 'approve' else 'rejected'
    notify_resident(
        visitor.resident,
        f'Visitor request {outcome}',
        f'{visitor.visitor_name} visitor request was {outcome}.',
        '/stays/my-visitors/'
    )
    messages.success(request, f'Request for {visitor.visitor_name} was {outcome}.')
    return redirect('stays:visitor_list')


@login_required
@require_POST
def visitor_checkin(request, visitor_id):
    if not staff_access_required(request.user):
        return redirect('auth')

    visitor = get_object_or_404(Visitor, id=visitor_id, status=Visitor.Status.APPROVED)
    visitor.status = Visitor.Status.CHECKED_IN
    visitor.check_in_at = timezone.now()
    visitor.recorded_by = request.user
    visitor.save(update_fields=['status', 'check_in_at', 'recorded_by'])
    notify_resident(
        visitor.resident,
        'Visitor checked in',
        f'{visitor.visitor_name} has arrived and was checked in.',
        '/stays/my-visitors/'
    )

    messages.success(request, f'{visitor.visitor_name} has been checked in.')
    return redirect('stays:visitor_list')


@login_required
@require_POST
def visitor_checkout(request, visitor_id):
    if not staff_access_required(request.user):
        return redirect('auth')

    visitor = get_object_or_404(Visitor, id=visitor_id, status=Visitor.Status.CHECKED_IN)
    visitor.status = Visitor.Status.CHECKED_OUT
    visitor.check_out_at = timezone.now()
    visitor.save(update_fields=['status', 'check_out_at'])
    notify_resident(
        visitor.resident,
        'Visitor checked out',
        f'{visitor.visitor_name} has left and was checked out.',
        '/stays/my-visitors/'
    )

    messages.success(request, f'{visitor.visitor_name} has been checked out.')
    return redirect('stays:visitor_list')


@login_required
def resident_visitor_history(request):
    if request.user.role != User.Role.RESIDENT:
        return redirect('auth')
    if not request.user.profile_completed:
        return redirect('complete_profile')

    if request.method == 'POST':
        form = ResidentVisitorRequestForm(request.POST)
        if form.is_valid():
            visitor = form.save(commit=False)
            visitor.resident = request.user
            visitor.status = Visitor.Status.PENDING
            visitor.check_in_at = None
            visitor.check_out_at = None
            visitor.approved_by = None
            visitor.reviewed_at = None
            visitor.recorded_by = None
            visitor.save()
            notify_staff(
                'New visitor request',
                f'{request.user.full_name or request.user.username} requested a visitor: {visitor.visitor_name}.',
                '/stays/visitors/'
            )
            messages.success(request, 'Visitor request submitted. It is pending staff approval.')
            return redirect('stays:resident_visitor_history')
    else:
        form = ResidentVisitorRequestForm()

    visitors = Visitor.objects.filter(resident=request.user).select_related(
        'approved_by'
    ).order_by('-created_at')

    return render(request, 'stays/resident_visitor_history.html', {
        'form': form,
        'visitors': visitors,
    })
