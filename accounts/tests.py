from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.test import SimpleTestCase, override_settings
from types import SimpleNamespace
from unittest.mock import Mock

from .views import validate_year_category_fields
from types import SimpleNamespace
from unittest.mock import Mock

from .views import validate_year_category_fields

from .password_validators import PasswordPolicyValidator


class PasswordPolicyValidatorTests(SimpleTestCase):
    def setUp(self):
        self.validator = PasswordPolicyValidator()

    def test_accepts_password_matching_policy(self):
        self.validator.validate("Hostel@123")

    def test_rejects_password_shorter_than_eight(self):
        with self.assertRaises(ValidationError):
            self.validator.validate("Ab@1234")

    def test_rejects_password_longer_than_fifteen(self):
        with self.assertRaises(ValidationError):
            self.validator.validate("Abcdefghij@12345")

    def test_requires_uppercase_lowercase_digit_and_special(self):
        for password in ("hostel@123", "HOSTEL@123", "Hostel@abc", "Hostel1234"):
            with self.subTest(password=password):
                with self.assertRaises(ValidationError):
                    self.validator.validate(password)

    @override_settings(AUTH_PASSWORD_VALIDATORS=[
        {"NAME": "accounts.password_validators.PasswordPolicyValidator"},
    ])
    def test_django_validate_password_uses_policy(self):
        validate_password("Hostel@123")
        with self.assertRaises(ValidationError):
            validate_password("hostel123")


class ResidentYearFieldValidationTests(SimpleTestCase):
    def setUp(self):
        self.year_field = SimpleNamespace(
            field_key='graduation_year',
            label='Graduation Year',
            field_type='NUMBER',
        )
        self.category = SimpleNamespace(
            custom_fields=SimpleNamespace(
                filter=Mock(return_value=[self.year_field])
            )
        )

    def test_rejects_negative_year(self):
        errors = validate_year_category_fields(
            self.category,
            {'graduation_year': '-2025'},
        )
        self.assertTrue(errors)

    def test_accepts_non_negative_whole_year(self):
        errors = validate_year_category_fields(
            self.category,
            {'graduation_year': '2025'},
        )
        self.assertEqual(errors, [])

    def test_rejects_fractional_year(self):
        errors = validate_year_category_fields(
            self.category,
            {'graduation_year': '2025.5'},
        )
        self.assertTrue(errors)

    def test_empty_optional_year_is_allowed(self):
        errors = validate_year_category_fields(
            self.category,
            {'graduation_year': ''},
        )
        self.assertEqual(errors, [])


class ResidentYearFieldValidationTests(SimpleTestCase):
    def setUp(self):
        self.year_field = SimpleNamespace(
            field_key='graduation_year',
            label='Graduation Year',
            field_type='NUMBER',
        )
        self.category = SimpleNamespace(
            custom_fields=SimpleNamespace(
                filter=Mock(return_value=[self.year_field])
            )
        )

    def test_rejects_negative_year(self):
        errors = validate_year_category_fields(
            self.category,
            {'graduation_year': '-2025'},
        )
        self.assertTrue(errors)

    def test_accepts_non_negative_whole_year(self):
        errors = validate_year_category_fields(
            self.category,
            {'graduation_year': '2025'},
        )
        self.assertEqual(errors, [])

    def test_rejects_fractional_year(self):
        errors = validate_year_category_fields(
            self.category,
            {'graduation_year': '2025.5'},
        )
        self.assertTrue(errors)

    def test_empty_optional_year_is_allowed(self):
        errors = validate_year_category_fields(
            self.category,
            {'graduation_year': ''},
        )
        self.assertEqual(errors, [])
