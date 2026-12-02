from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from wardens.reports import _safe_csv_cell


User = get_user_model()


class WardenReportAccessTests(TestCase):
    def setUp(self):
        self.resident = User.objects.create_user(
            username="report-resident",
            email="report-resident@example.test",
            password="Test-password-123!",
            role=User.Role.RESIDENT,
        )
        self.warden = User.objects.create_user(
            username="report-warden",
            email="report-warden@example.test",
            password="Test-password-123!",
            role=User.Role.WARDEN,
        )

    def test_resident_cannot_access_warden_reports(self):
        self.client.force_login(self.resident)
        response = self.client.get(reverse("warden_reports"))
        self.assertEqual(response.status_code, 403)

    def test_warden_can_open_report_center(self):
        self.client.force_login(self.warden)
        response = self.client.get(reverse("warden_reports"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Reports &amp; exports")

    def test_csv_export_returns_attachment_for_valid_report(self):
        self.client.force_login(self.warden)
        response = self.client.get(
            reverse("warden_reports"),
            {"type": "occupancy", "export": "csv"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "text/csv; charset=utf-8")
        self.assertIn("attachment;", response["Content-Disposition"])

    def test_csv_export_escapes_formula_like_cells(self):
        for value in ("=1+1", " +cmd", "-10", "@SUM(A1:A2)"):
            with self.subTest(value=value):
                self.assertTrue(_safe_csv_cell(value).startswith("'"))
        self.assertEqual(_safe_csv_cell("normal text"), "normal text")
