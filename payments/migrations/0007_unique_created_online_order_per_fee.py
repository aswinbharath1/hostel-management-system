from django.db import migrations, models


def close_duplicate_created_orders(apps, schema_editor):
    OnlinePaymentOrder = apps.get_model('payments', 'OnlinePaymentOrder')
    db_alias = schema_editor.connection.alias
    fee_ids = (
        OnlinePaymentOrder.objects.using(db_alias)
        .filter(status='CREATED')
        .values_list('fee_id', flat=True)
        .distinct()
    )
    for fee_id in fee_ids.iterator():
        orders = list(
            OnlinePaymentOrder.objects.using(db_alias)
            .filter(fee_id=fee_id, status='CREATED')
            .order_by('-created_at', '-pk')
        )
        for duplicate in orders[1:]:
            duplicate.status = 'FAILED'
            duplicate.save(using=db_alias, update_fields=['status'])


class Migration(migrations.Migration):
    dependencies = [
        ('payments', '0006_payment_advance_adjustment_and_settlement_choices'),
    ]

    operations = [
        migrations.RunPython(
            close_duplicate_created_orders,
            migrations.RunPython.noop,
        ),
        migrations.AddConstraint(
            model_name='onlinepaymentorder',
            constraint=models.UniqueConstraint(
                fields=('fee',),
                condition=models.Q(status='CREATED'),
                name='unique_created_online_order_per_fee',
            ),
        ),
    ]
