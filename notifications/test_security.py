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
