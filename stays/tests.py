from datetime import timedelta

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import User
from .models import Visitor


class VisitorApprovalWorkflowTests(TestCase):
    def setUp(self):
        self.resident = User.objects.create_user(
            username='resident-visitor-test',
            email='resident-visitor-test@example.com',
            password='Test-pass-12345',
            role=User.Role.RESIDENT,
            profile_completed=True,
        )
        self.admin = User.objects.create_user(
            username='visitor-admin-test',
            email='visitor-admin-test@example.com',
            password='Test-pass-12345',
            role=User.Role.ADMIN,
        )

    def test_resident_request_starts_pending_and_staff_can_progress_lifecycle(self):
        self.client.force_login(self.resident)
        expected = (timezone.now() + timedelta(days=1)).strftime('%Y-%m-%dT%H:%M')
        response = self.client.post(reverse('stays:resident_visitor_history'), {
            'visitor_name': 'Test Visitor',
            'relationship': 'Parent',
            'phone_number': '9876543210',
            'purpose': 'Visit resident',
            'expected_visit_at': expected,
        })
        self.assertRedirects(response, reverse('stays:resident_visitor_history'))
        visitor = Visitor.objects.get(resident=self.resident)
        self.assertEqual(visitor.status, Visitor.Status.PENDING)
        self.assertIsNone(visitor.check_in_at)

        self.client.force_login(self.admin)
        response = self.client.post(reverse('stays:visitor_review', args=[visitor.id, 'approve']))
        self.assertRedirects(response, reverse('stays:visitor_list'))
        visitor.refresh_from_db()
        self.assertEqual(visitor.status, Visitor.Status.APPROVED)
        self.assertEqual(visitor.approved_by, self.admin)

        self.client.post(reverse('stays:visitor_checkin', args=[visitor.id]))
        visitor.refresh_from_db()
        self.assertEqual(visitor.status, Visitor.Status.CHECKED_IN)
        self.assertIsNotNone(visitor.check_in_at)

        self.client.post(reverse('stays:visitor_checkout', args=[visitor.id]))
        visitor.refresh_from_db()
        self.assertEqual(visitor.status, Visitor.Status.CHECKED_OUT)
        self.assertIsNotNone(visitor.check_out_at)

    def test_resident_cannot_access_staff_approval_endpoint(self):
        visitor = Visitor.objects.create(
            visitor_name='Visitor',
            relationship='Friend',
            phone_number='9876543210',
            resident=self.resident,
            status=Visitor.Status.PENDING,
        )
        self.client.force_login(self.resident)
        response = self.client.post(reverse('stays:visitor_review', args=[visitor.id, 'approve']))
        self.assertRedirects(response, reverse('auth'))
        visitor.refresh_from_db()
        self.assertEqual(visitor.status, Visitor.Status.PENDING)
