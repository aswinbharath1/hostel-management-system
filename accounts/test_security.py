from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from accounts.models import ResidentCategory


User = get_user_model()


class ResidentCategoryPermissionTests(TestCase):
    def setUp(self):
        self.student_category = ResidentCategory.objects.create(
            name='Student',
            slug='student',
            is_active=True,
            attendance_enabled=True,
        )
        self.intern_category = ResidentCategory.objects.create(
            name='Intern',
            slug='intern',
            is_active=True,
            attendance_enabled=False,
        )
        self.resident = User.objects.create_user(
            username='category-resident',
            email='category-resident@example.test',
            password='Test-password-123!',
            role=User.Role.RESIDENT,
            category=self.student_category,
        )
        self.client.force_login(self.resident)

    def test_resident_cannot_change_category_through_profile_edit(self):
        response = self.client.post(
            reverse('edit_profile'),
            {
                'full_name': 'Test Resident',
                'phone_number': '9876543210',
                'date_of_birth': '2000-01-01',
                'gender': User.Gender.OTHER,
                'address': 'Test address',
                'emergency_contact_name': 'Emergency Contact',
                'emergency_contact_number': '9876543211',
                'category': str(self.intern_category.id),
            },
        )
        self.assertEqual(response.status_code, 302)
        self.resident.refresh_from_db()
        self.assertEqual(self.resident.category_id, self.student_category.id)
