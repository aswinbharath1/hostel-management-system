from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, get_object_or_404, redirect

from .models import Notification





@login_required
def notification_list(request):
    notifications = Notification.objects.filter(
        recipient=request.user
    )

    context = {
        'notifications': notifications,
        'unread_count': notifications.filter(is_read=False).count(),
    }

    return render(
        request,
        'notifications/notification_list.html',
        context
    )


@login_required
def open_notification(request, notification_id):
    notification = get_object_or_404(
        Notification,
        id=notification_id,
        recipient=request.user
    )

    notification.is_read = True
    notification.save(update_fields=['is_read'])

    return redirect(notification.link)