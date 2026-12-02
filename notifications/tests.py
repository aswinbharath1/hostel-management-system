from datetime import timedelta

from django.contrib.auth import get_user_model
from django.utils import timezone
from django.test import TestCase

from accounts.models import ResidentCategory
from notifications.models import Notification
from notifications.services import notify_staff, notify_residents_for_notice
from notices.models import Notice


User = get_user_model()


class NotificationDeliveryTests(TestCase):
    def create_user(self, username, role, category=None):
        return User.objects.create_user(
            username=username,
            email=f'{username}@example.test',
            password='Test-password-123!',
            role=role,
            category=category,
        )

    def test_staff_notification_reaches_active_warden_and_admin_only(self):
        warden = self.create_user('notify-warden', User.Role.WARDEN)
        admin = self.create_user('notify-admin', User.Role.ADMIN)
        resident = self.create_user('notify-resident', User.Role.RESIDENT)
        inactive_warden = self.create_user('notify-inactive', User.Role.WARDEN)
        inactive_warden.is_active = False
        inactive_warden.save(update_fields=['is_active'])

        notify_staff('New request', 'A request arrived.', '/wardens/')

        self.assertEqual(
            set(Notification.objects.values_list('recipient_id', flat=True)),
            {warden.id, admin.id},
        )
        self.assertFalse(Notification.objects.filter(recipient=resident).exists())
        self.assertFalse(Notification.objects.filter(recipient=inactive_warden).exists())

    def test_published_notice_notifies_matching_category_only(self):
        category_a = ResidentCategory.objects.create(
            name='Category A',
            slug='category-a',
        )
        category_b = ResidentCategory.objects.create(
            name='Category B',
            slug='category-b',
        )
        resident_a = self.create_user('notice-resident-a', User.Role.RESIDENT, category_a)
        resident_b = self.create_user('notice-resident-b', User.Role.RESIDENT, category_b)
        notice = Notice.objects.create(
            title='Category A notice',
            message='Notice content',
            target_category=category_a,
            is_published=True,
            is_active=True,
        )

        notify_residents_for_notice(notice)

        self.assertEqual(
            list(Notification.objects.values_list('recipient_id', flat=True)),
            [resident_a.id],
        )
        self.assertFalse(Notification.objects.filter(recipient=resident_b).exists())

    def test_unpublished_notice_does_not_notify_residents(self):
        self.create_user('notice-resident-unpublished', User.Role.RESIDENT)
        notice = Notice.objects.create(
            title='Draft notice',
            message='Not published',
            is_published=False,
            is_active=True,
        )

        notify_residents_for_notice(notice)

        self.assertEqual(Notification.objects.count(), 0)

    def test_published_notice_only_notifies_each_resident_once(self):
        resident = self.create_user('notice-resident-once', User.Role.RESIDENT)
        notice = Notice.objects.create(
            title='One-time notice',
            message='Notice content',
            is_published=True,
            is_active=True,
        )

        notify_residents_for_notice(notice)
        notify_residents_for_notice(notice)

        self.assertEqual(
            Notification.objects.filter(recipient=resident).count(),
            1,
        )

    def test_expired_notice_does_not_notify_residents(self):
        resident = self.create_user('notice-resident-expired', User.Role.RESIDENT)
        notice = Notice.objects.create(
            title='Expired notice',
            message='Old notice',
            is_published=True,
            is_active=True,
            expires_at=timezone.now() - timedelta(days=1),
        )

        notify_residents_for_notice(notice)

        self.assertFalse(Notification.objects.filter(recipient=resident).exists())
