from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from notifications.models import Notification


User = get_user_model()


class NotificationSecurityTests(TestCase):
    def setUp(self):
        self.resident = User.objects.create_user(
            username='notification-resident',
            email='notification-resident@example.test',
            password='Test-password-123!',
            role=User.Role.RESIDENT,
        )
        self.notification = Notification.objects.create(
            recipient=self.resident,
            title='Test',
            message='Notification body',
            link='https://attacker.example/redirect',
        )
        self.client.force_login(self.resident)

    def test_open_notification_rejects_get(self):
        response = self.client.get(
            reverse('open_notification', args=[self.notification.id])
        )
        self.assertEqual(response.status_code, 405)
        self.notification.refresh_from_db()
        self.assertFalse(self.notification.is_read)

    def test_open_notification_does_not_redirect_off_site(self):
        response = self.client.post(
            reverse('open_notification', args=[self.notification.id])
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse('notification_list'))

    def test_unread_count_is_private_to_signed_in_user(self):
        other_resident = User.objects.create_user(
            username='other-notification-resident',
            email='other-notification-resident@example.test',
            password='Test-password-123!',
            role=User.Role.RESIDENT,
        )
        Notification.objects.create(
            recipient=self.resident,
            title='Unread for me',
            message='Unread',
            link='/residents/dashboard/',
        )
        Notification.objects.create(
            recipient=self.resident,
            title='Already read',
            message='Read',
            link='/residents/dashboard/',
            is_read=True,
        )
        Notification.objects.create(
            recipient=other_resident,
            title='Other user unread',
            message='Not mine',
            link='/residents/dashboard/',
        )

        response = self.client.get(reverse('notification_unread_count'))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {'count': 1})

    def test_resident_cannot_open_another_users_notification(self):
        other_resident = User.objects.create_user(
            username='other-notification-owner',
            email='other-notification-owner@example.test',
            password='Test-password-123!',
            role=User.Role.RESIDENT,
        )
        other_notification = Notification.objects.create(
            recipient=other_resident,
            title='Private notification',
            message='Not yours',
            link='/residents/dashboard/',
        )

        response = self.client.post(
            reverse('open_notification', args=[other_notification.id])
        )

        self.assertEqual(response.status_code, 404)
        other_notification.refresh_from_db()
        self.assertFalse(other_notification.is_read)

