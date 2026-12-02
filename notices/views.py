
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q
from django.utils import timezone
from django.views.decorators.http import require_POST

from .models import Notice
from .forms import NoticeForm
from notifications.services import notify_residents_for_notice


def can_manage_notices(user):
    return user.is_authenticated and user.role.upper() in [
        'ADMIN',
        'WARDEN',
    ]


def get_visible_notices(user):
    now = timezone.now()

    notices = Notice.objects.filter(
        is_published=True,
        is_active=True
    ).filter(
        Q(expires_at__isnull=True) | Q(expires_at__gt=now)
    )

    # Show notices for everyone or for this resident's category.
    if user.category:
        notices = notices.filter(
            Q(target_category__isnull=True)
            | Q(target_category=user.category)
        )
    else:
        notices = notices.filter(
            target_category__isnull=True
        )

    return notices


@login_required
def notices_list(request):
    if request.user.role.upper() != 'RESIDENT':
        return redirect('auth')

    notices = get_visible_notices(request.user)

    return render(request, 'notices/notice_list.html', {
        'notices': notices,
    })


@login_required
def notice_detail(request, notice_id):
    if request.user.role.upper() != 'RESIDENT':
        return redirect('auth')

    notice = get_object_or_404(
        get_visible_notices(request.user),
        id=notice_id
    )

    return render(request, 'notices/notice_detail.html', {
        'notice': notice,
    })


@login_required
def notice_manage(request):
    if not can_manage_notices(request.user):
        return redirect('auth')

    notices = Notice.objects.select_related(
        'target_category',
        'created_by'
    ).all()

    return render(request, 'notices/notice_manage.html', {
        'notices': notices,
    })


@login_required
def notice_create(request):
    if not can_manage_notices(request.user):
        return redirect('auth')

    if request.method == 'POST':
        form = NoticeForm(request.POST)

        if form.is_valid():
            notice = form.save(commit=False)
            notice.created_by = request.user
            notice.save()
            notify_residents_for_notice(notice)

            messages.success(
                request,
                'Notice created successfully.'
            )

            return redirect('notices:notice_manage')

    else:
        form = NoticeForm()

    return render(request, 'notices/notice_form.html', {
        'form': form,
        'page_title': 'Create Notice',
    })


@login_required
def notice_edit(request, notice_id):
    if not can_manage_notices(request.user):
        return redirect('auth')

    notice = get_object_or_404(Notice, id=notice_id)

    if request.method == 'POST':
        form = NoticeForm(request.POST, instance=notice)

        if form.is_valid():
            was_published = notice.is_published and notice.is_active
            notice = form.save()
            if not was_published and notice.is_published and notice.is_active:
                notify_residents_for_notice(notice)

            messages.success(
                request,
                'Notice updated successfully.'
            )

            return redirect('notices:notice_manage')

    else:
        form = NoticeForm(instance=notice)

    return render(request, 'notices/notice_form.html', {
        'form': form,
        'page_title': 'Edit Notice',
    })


@login_required
@require_POST
def notice_delete(request, notice_id):
    if not can_manage_notices(request.user):
        return redirect('auth')

    notice = get_object_or_404(Notice, id=notice_id)
    notice.delete()

    messages.success(
        request,
        'Notice deleted successfully.'
    )

    return redirect('notices:notice_manage')
