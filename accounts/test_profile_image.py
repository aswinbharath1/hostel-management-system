import io
import tempfile

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

from accounts.models import ResidentCategory

User = get_user_model()


class ResidentProfileImageTests(TestCase):
    def setUp(self):
        self.media_directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.media_directory.cleanup)
        self._media_settings = override_settings(MEDIA_ROOT=self.media_directory.name)
        self._media_settings.enable()
        self.addCleanup(self._media_settings.disable)
        self.category = ResidentCategory.objects.create(
            name='Profile Photo Resident', slug='profile-photo-resident', is_active=True,
        )
        self.resident = User.objects.create_user(
            username='profile-photo-resident', email='profile-photo-resident@example.test',
            password='Test-password-123!', role=User.Role.RESIDENT,
            category=self.category, profile_completed=True,
            full_name='Profile Photo Resident', phone_number='9876543210',
            date_of_birth='2000-01-01', gender=User.Gender.OTHER,
            address='Test address', emergency_contact_name='Emergency Contact',
            emergency_contact_number='9876543211',
        )
        self.client.force_login(self.resident)

    def make_image_upload(self):
        buffer = io.BytesIO()
        Image.new('RGB', (32, 32), color='blue').save(buffer, format='PNG')
        return SimpleUploadedFile('resident-photo.png', buffer.getvalue(), content_type='image/png')

    def profile_post_data(self):
        return {
            'full_name': 'Profile Photo Resident', 'phone_number': '9876543210',
            'date_of_birth': '2000-01-01', 'gender': User.Gender.OTHER,
            'address': 'Test address', 'emergency_contact_name': 'Emergency Contact',
            'emergency_contact_number': '9876543211',
        }

    def test_uploaded_photo_is_saved_and_used_in_profile_and_navbar(self):
        response = self.client.post(reverse('edit_profile'), {
            **self.profile_post_data(), 'profile_image': self.make_image_upload(),
        })
        self.assertRedirects(response, reverse('resident_profile'))
        self.resident.refresh_from_db()
        self.assertTrue(self.resident.profile_image)
        self.assertTrue(self.resident.profile_image.storage.exists(self.resident.profile_image.name))
        profile_response = self.client.get(reverse('resident_profile'))
        image_url = reverse('resident_profile_image', args=[self.resident.pk])
        self.assertContains(profile_response, image_url)
        self.assertContains(profile_response, 'profile-avatar has-image')
        self.assertContains(profile_response, 'resident-user-avatar has-image')
        image_response = self.client.get(image_url)
        try:
            self.assertEqual(image_response.status_code, 200)
            self.assertEqual(image_response['Content-Type'], 'image/png')
        finally:
            # FileResponse streams from an open file; close it before the
            # temporary MEDIA_ROOT is removed (required on Windows).
            image_response.close()

    def test_non_image_upload_is_rejected(self):
        invalid_upload = SimpleUploadedFile('not-an-image.png', b'not an image', content_type='image/png')
        response = self.client.post(reverse('edit_profile'), {
            **self.profile_post_data(), 'profile_image': invalid_upload,
        })
        self.assertEqual(response.status_code, 200)
        self.resident.refresh_from_db()
        self.assertFalse(self.resident.profile_image)

    def test_resident_can_remove_existing_photo(self):
        self.client.post(reverse('edit_profile'), {
            **self.profile_post_data(), 'profile_image': self.make_image_upload(),
        })
        self.resident.refresh_from_db()
        old_name = self.resident.profile_image.name
        storage = self.resident.profile_image.storage
        response = self.client.post(reverse('edit_profile'), {
            **self.profile_post_data(), 'clear_profile_image': 'on',
        })
        self.assertRedirects(response, reverse('resident_profile'))
        self.resident.refresh_from_db()
        self.assertFalse(self.resident.profile_image)
        self.assertFalse(storage.exists(old_name))

    def test_another_resident_cannot_view_private_profile_photo(self):
        self.client.post(reverse('edit_profile'), {
            **self.profile_post_data(), 'profile_image': self.make_image_upload(),
        })
        other_category = ResidentCategory.objects.create(
            name='Other Photo Category', slug='other-photo-category'
        )
        other_resident = User.objects.create_user(
            username='other-photo-resident', email='other-photo-resident@example.test',
            password='Test-password-123!', role=User.Role.RESIDENT,
            category=other_category, profile_completed=True,
        )
        self.client.force_login(other_resident)
        response = self.client.get(reverse('resident_profile_image', args=[self.resident.pk]))
        self.assertEqual(response.status_code, 404)
