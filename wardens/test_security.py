from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from wardens.reports import _safe_csv_cell


User = get_user_model()


class ReportSecurityTests(TestCase):
    def setUp(self):
        self.warden = User.objects.create_user(
            username='security-warden',
            email='security-warden@example.test',
            password='Test-password-123!',
            role=User.Role.WARDEN,
        )
        self.resident = User.objects.create_user(
            username='security-resident',
            email='security-resident@example.test',
            password='Test-password-123!',
            role=User.Role.RESIDENT,
        )

    def test_report_page_requires_login(self):
        response = self.client.get(reverse('warden_reports'))
        self.assertEqual(response.status_code, 302)

    def test_resident_cannot_access_warden_reports(self):
        self.client.force_login(self.resident)
        response = self.client.get(reverse('warden_reports'))
        self.assertEqual(response.status_code, 403)

    def test_warden_can_access_report_page(self):
        self.client.force_login(self.warden)
        response = self.client.get(reverse('warden_reports'))
        self.assertEqual(response.status_code, 200)

    def test_csv_formula_prefix_is_neutralized(self):
        self.assertEqual(_safe_csv_cell('=1+1'), "'=1+1")
        self.assertEqual(_safe_csv_cell('  @SUM(A1:A2)'), "'  @SUM(A1:A2)")
        self.assertEqual(_safe_csv_cell('Resident name'), 'Resident name')

    def test_csv_export_neutralizes_user_controlled_cells(self):
        from complaints.models import Complaint

        Complaint.objects.create(
            resident=self.resident,
            facility=Complaint.Facility.OTHER,
            title='=HYPERLINK("https://bad.example","click")',
            description='Test complaint',
        )
        self.client.force_login(self.warden)
        response = self.client.get(
            reverse('warden_reports'),
            {'type': 'complaint', 'export': 'csv'},
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn(
            b"'=HYPERLINK",
            response.content,
        )
