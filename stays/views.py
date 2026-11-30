
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from django.views.decorators.http import require_POST

from .forms import VisitorForm
from .models import Visitor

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

    if request.method == 'POST':
        form = VisitorForm(request.POST)

        if form.is_valid():
            visitor = form.save(commit=False)
            visitor.recorded_by = request.user
            visitor.check_in_at = timezone.now()
            visitor.check_out_at = None
            visitor.save()

            messages.success(
                request,
                'Visitor registered and checked in successfully.'
            )
            return redirect('stays:visitor_list')

    else:
        form = VisitorForm()

    visitors = Visitor.objects.select_related(
        'resident',
        'recorded_by',
    ).order_by('-check_in_at')

    active_visitors = visitors.filter(
        check_out_at__isnull=True
    )

    context = {
        'form': form,
        'visitors': visitors,
        'active_visitors': active_visitors,
    }

    return render(
        request,
        'stays/visitor_list.html',
        context
    )


@login_required
@require_POST
def visitor_checkout(request, visitor_id):
    if not staff_access_required(request.user):
        return redirect('auth')

    visitor = get_object_or_404(
        Visitor,
        id=visitor_id,
        check_out_at__isnull=True,
    )

    visitor.check_out_at = timezone.now()
    visitor.save(update_fields=['check_out_at'])

    messages.success(
        request,
        f'{visitor.visitor_name} has been checked out.'
    )

    return redirect('stays:visitor_list')



#resident side visitor views
@login_required
def resident_visitor_history(request):
    if request.user.role != User.Role.RESIDENT:
        return redirect('auth')

    if not request.user.profile_completed:
        return redirect('complete_profile')

    visitors = Visitor.objects.filter(
        resident=request.user
    ).order_by('-check_in_at')

    context = {
        'visitors': visitors,
    }

    return render(
        request,
        'stays/resident_visitor_history.html',
        context
    )