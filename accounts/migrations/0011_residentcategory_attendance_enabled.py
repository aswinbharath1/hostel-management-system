from django.db import migrations, models


def enable_student_attendance(apps, schema_editor):
    ResidentCategory = apps.get_model('accounts', 'ResidentCategory')
    for category in ResidentCategory.objects.all():
        key = f"{category.slug} {category.name}".lower()
        if 'student' in key:
            category.attendance_enabled = True
            category.save(update_fields=['attendance_enabled'])


class Migration(migrations.Migration):
    dependencies = [
        ('accounts', '0010_residentcategoryfield'),
    ]

    operations = [
        migrations.AddField(
            model_name='residentcategory',
            name='attendance_enabled',
            field=models.BooleanField(
                default=False,
                help_text='Enable daily attendance tracking for residents in this category.'
            ),
        ),
        migrations.RunPython(enable_student_attendance, migrations.RunPython.noop),
    ]
