from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('payments', '0005_onlinepaymentorder_razorpay_payment_id'),
    ]

    operations = [
        migrations.AlterField(
            model_name='payment',
            name='payment_method',
            field=models.CharField(
                choices=[
                    ('CASH', 'Cash'),
                    ('UPI', 'UPI'),
                    ('BANK_TRANSFER', 'Bank Transfer'),
                    ('CARD', 'Card'),
                    ('ADVANCE_ADJUSTMENT', 'Advance Adjustment'),
                ],
                max_length=20,
            ),
        ),
        migrations.AlterField(
            model_name='rentadvance',
            name='settlement_choice',
            field=models.CharField(
                blank=True,
                choices=[
                    ('REFUND', 'Refund Full Advance'),
                    ('DEDUCT_REFUND', 'Deduct Rent and Refund Balance'),
                    ('ADJUSTMENT', 'Adjust Against Rent'),
                ],
                max_length=20,
            ),
        ),
    ]
