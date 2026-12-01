from django.db import models
from django.conf import settings
from django.utils import timezone



class VacateRequest(models.Model):

    class Status(models.TextChoices):
        PENDING = 'PENDING', 'Pending'
        APPROVED = 'APPROVED', 'Approved'
        REJECTED = 'REJECTED', 'Rejected'

    allocation = models.ForeignKey(
        'allocations.Allocation',
        on_delete=models.PROTECT,
        related_name='vacate_requests'
    )
    requested_vacate_date = models.DateField()
    reason = models.TextField(blank=True)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING
    )
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='reviewed_vacate_requests'
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Vacate request - {self.allocation.resident} ({self.get_status_display()})"


class Attendance(models.Model):
    class Status(models.TextChoices):
        PRESENT = 'PRESENT', 'Present'
        ABSENT = 'ABSENT', 'Absent'
        LEAVE = 'LEAVE', 'Leave'

    resident = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='attendance_records'
    )
    attendance_date = models.DateField()
    status = models.CharField(max_length=10, choices=Status.choices)
    marked_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='marked_attendance_records'
    )
    remarks = models.CharField(max_length=250, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-attendance_date', 'resident__full_name']
        constraints = [
            models.UniqueConstraint(
                fields=['resident', 'attendance_date'],
                name='unique_resident_attendance_per_day'
            )
        ]

    def clean(self):
        super().clean()
        from django.core.exceptions import ValidationError

        if self.resident_id:
            resident = self.resident
            category_key = (
                f"{resident.category.slug} {resident.category.name}".lower()
                if resident.category else ''
            )
            if resident.role != 'RESIDENT' or not resident.category or not resident.category.attendance_enabled:
                raise ValidationError({
                    'resident': 'Attendance is not enabled for this resident category.'
                })

        if self.attendance_date and self.attendance_date > timezone.localdate():
            raise ValidationError({
                'attendance_date': 'Attendance cannot be recorded for a future date.'
            })

        if self.marked_by_id and self.marked_by.role != 'WARDEN':
            raise ValidationError({
                'marked_by': 'Attendance must be recorded by a Warden.'
            })

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.resident} - {self.attendance_date} - {self.get_status_display()}'
