import accounts.models
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('accounts', '0011_residentcategory_attendance_enabled')]
    operations = [
        migrations.AddField(
            model_name='user', name='profile_image',
            field=models.ImageField(blank=True, upload_to=accounts.models.resident_profile_image_upload_to),
        ),
    ]
