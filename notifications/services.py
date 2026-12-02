from django.contrib.auth import get_user_model
from django.urls import reverse

from .models import Notification


def notify_staff(title, message, link):
    """Create an unread notification for each active Warden and Admin."""
    User = get_user_model()
    staff = User.objects.filter(
        is_active=True,
        role__in=('WARDEN', 'ADMIN'),
    )
    Notification.objects.bulk_create([
        Notification(
            recipient=user,
            title=title,
            message=message,
            link=link,
        )
        for user in staff
    ])


def notify_resident(resident, title, message, link):
    if resident and resident.is_active:
        Notification.objects.create(
            recipient=resident,
            title=title,
            message=message,
            link=link,
        )


def notify_residents_for_notice(notice):
    """Notify residents only when a notice is published and active."""
    if not notice.is_published or not notice.is_active:
        return

    User = get_user_model()
    residents = User.objects.filter(
        is_active=True,
        role='RESIDENT',
    )
    if notice.target_category_id:
        residents = residents.filter(category_id=notice.target_category_id)

    Notification.objects.bulk_create([
        Notification(
            recipient=resident,
            title=f'New notice: {notice.title}',
            message='A new hostel notice has been published.',
            link=reverse('notices:notices_list'),
        )
        for resident in residents
    ])
