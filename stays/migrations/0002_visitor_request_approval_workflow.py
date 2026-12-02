# Generated for visitor request and approval lifecycle.
import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


def map_existing_visits(apps, schema_editor):
    Visitor = apps.get_model('stays', 'Visitor')
    Visitor.objects.filter(check_out_at__isnull=True).update(status='CHECKED_IN')
    Visitor.objects.filter(check_out_at__isnull=False).update(status='CHECKED_OUT')


class Migration(migrations.Migration):
    dependencies = [
        ('stays', '0001_initial'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AddField(
            model_name='visitor',
            name='expected_visit_at',
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='visitor',
            name='status',
            field=models.CharField(
                choices=[
                    ('PENDING', 'Pending'),
                    ('APPROVED', 'Approved'),
                    ('REJECTED', 'Rejected'),
                    ('CHECKED_IN', 'Checked In'),
                    ('CHECKED_OUT', 'Checked Out'),
                ],
                default='PENDING',
                max_length=20,
            ),
        ),
        migrations.AddField(
            model_name='visitor',
            name='approval_note',
            field=models.CharField(blank=True, max_length=255),
        ),
        migrations.AddField(
            model_name='visitor',
            name='reviewed_at',
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='visitor',
            name='approved_by',
            field=models.ForeignKey(
                blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL,
                related_name='approved_visitors', to=settings.AUTH_USER_MODEL,
            ),
        ),
        migrations.RunPython(map_existing_visits, migrations.RunPython.noop),
        migrations.AlterField(
            model_name='visitor',
            name='check_in_at',
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AlterModelOptions(
            name='visitor',
            options={
                'ordering': ['-created_at'],
                'verbose_name': 'Visitor',
                'verbose_name_plural': 'Visitors',
            },
        ),
    ]
