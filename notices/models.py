
from django.conf import settings
from django.db import models
from django.utils import timezone

from accounts.models import ResidentCategory


class Notice(models.Model):

    title = models.CharField(max_length=200)

    message = models.TextField()

    # Leave blank to show the notice to all resident categories.
    target_category = models.ForeignKey(
        ResidentCategory,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='notices'
    )

    is_published = models.BooleanField(default=False)

    is_active = models.BooleanField(default=True)

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='created_notices'
    )

    created_at = models.DateTimeField(auto_now_add=True)

    expires_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text='Optional. The notice will stop appearing after this date and time.'
    )

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.title

    @property
    def is_expired(self):
        return (
            self.expires_at is not None
            and self.expires_at <= timezone.now()
        )
