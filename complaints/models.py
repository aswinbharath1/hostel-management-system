from django.db import models
from django.conf import settings

# Create your models here.



class Complaint(models.Model):

    class Facility(models.TextChoices):
        WATER = 'WATER', 'Water Supply'
        BATHROOM = 'BATHROOM', 'Bathroom / Washroom'
        ELECTRICITY = 'ELECTRICITY', 'Electricity'
        ROOM_MAINTENANCE = 'ROOM_MAINTENANCE', 'Room Maintenance'
        WIFI = 'WIFI', 'Wi-Fi / Internet'
        CLEANING = 'CLEANING', 'Cleaning'
        FURNITURE = 'FURNITURE', 'Furniture'
        OTHER = 'OTHER', 'Other Facility'

    class Status(models.TextChoices):
        SENT = 'SENT', 'Sent'
        REVIEWING = 'REVIEWING', 'Reviewing'
        IN_PROGRESS = 'IN_PROGRESS', 'In Progress'
        RESOLVED = 'RESOLVED', 'Resolved'
        REJECTED = 'REJECTED', 'Rejected'

    resident = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='complaints'
    )

    facility = models.CharField(
        max_length=30,
        choices=Facility.choices
    )

    title = models.CharField(max_length=150)

    description = models.TextField()

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.SENT
    )

    response = models.TextField(blank=True)

    handled_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='handled_complaints'
    )

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.title} - {self.resident.full_name}'
