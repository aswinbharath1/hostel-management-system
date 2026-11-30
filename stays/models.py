
from django.db import models
from django.conf import settings
from django.core.exceptions import ValidationError
from django.utils import timezone


class Visitor(models.Model):
    visitor_name = models.CharField(max_length=100)

    relationship = models.CharField(max_length=50)

    phone_number = models.CharField(max_length=15)

    resident = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='visitors'
    )

    purpose = models.CharField(
        max_length=255,
        blank=True
    )

    check_in_at = models.DateTimeField(
        default=timezone.now
    )

    check_out_at = models.DateTimeField(
        null=True,
        blank=True
    )

    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='recorded_visitors'
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    class Meta:
        ordering = ['-check_in_at']
        verbose_name = 'Visitor'
        verbose_name_plural = 'Visitors'

    def clean(self):
        if self.resident_id and self.resident.role != 'RESIDENT':
            raise ValidationError({
                'resident': 'Select a valid resident.'
            })

        if (
            self.check_out_at
            and self.check_out_at < self.check_in_at
        ):
            raise ValidationError({
                'check_out_at': 'Check-out cannot be before check-in.'
            })

    @property
    def is_checked_in(self):
        return self.check_out_at is None

    def __str__(self):
        return f'{self.visitor_name} - {self.resident}'
