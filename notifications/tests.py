from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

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

    def test_published_notice_notification_is_not_duplicated(self):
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
            Notification.objects.filter(recipient=resident, link=f'/notices/{notice.id}/').count(),
            1,
        )

    def test_unread_count_endpoint_returns_only_signed_in_users_count(self):
        resident = self.create_user('notification-count-resident', User.Role.RESIDENT)
        other_resident = self.create_user('notification-count-other', User.Role.RESIDENT)
        Notification.objects.create(
            recipient=resident,
            title='Unread one',
            message='First',
            link='/residents/dashboard/',
        )
        Notification.objects.create(
            recipient=resident,
            title='Read one',
            message='Second',
            link='/residents/dashboard/',
            is_read=True,
        )
        Notification.objects.create(
            recipient=other_resident,
            title='Other unread',
            message='Third',
            link='/residents/dashboard/',
        )

        self.client.force_login(resident)
        response = self.client.get(reverse('notification_unread_count'))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['count'], 1)
