from django.contrib import admin
from django.forms.models import BaseInlineFormSet
from django.core.exceptions import ValidationError
from .models import Fee, Payment, RentAdvance


class PaymentInlineFormSet(BaseInlineFormSet):
    def clean(self):
        super().clean()
        if any(self.errors):
            return

        total_payments = 0
        for form in self.forms:
            if not hasattr(form, 'cleaned_data') or not form.cleaned_data:
                continue
            if form.cleaned_data.get('DELETE'):
                continue
            amount = form.cleaned_data.get('amount')
            if amount:
                total_payments += amount

        if self.instance.pk and total_payments > self.instance.amount:
            raise ValidationError(
                'Total recorded payments cannot exceed the rent bill amount.'
            )


class PaymentInline(admin.TabularInline):
    model = Payment
    formset = PaymentInlineFormSet
    extra = 1
    fields = (
        'amount',
        'payment_method',
        'transaction_ref',
        'received_by',
        'paid_at',
        'notes',
    )


@admin.register(Fee)
class FeeAdmin(admin.ModelAdmin):
    list_display = (
        'allocation',
        'period_start',
        'period_end',
        'amount',
        'admin_total_paid',
        'admin_balance',
        'admin_status',
        'due_date',
    )
    list_filter = ('due_date',)
    search_fields = (
        'allocation__resident__username',
        'allocation__resident__full_name',
        'allocation__resident__email',
    )
    inlines = [PaymentInline]

    @admin.display(description='Paid')
    def admin_total_paid(self, obj):
        return obj.total_paid

    @admin.display(description='Balance')
    def admin_balance(self, obj):
        return obj.balance

    @admin.display(description='Status')
    def admin_status(self, obj):
        return obj.status


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = (
        'fee',
        'amount',
        'payment_method',
        'transaction_ref',
        'paid_at',
        'received_by',
    )
    list_filter = ('payment_method', 'paid_at')
    search_fields = (
        'fee__allocation__resident__username',
        'fee__allocation__resident__full_name',
        'transaction_ref',
    )
    readonly_fields = ('paid_at',)


@admin.register(RentAdvance)
class RentAdvanceAdmin(admin.ModelAdmin):
    list_display = (
        'allocation',
        'amount',
        'settlement_choice',
        'adjusted_amount',
        'refunded_amount',
        'settled_on',
    )
    list_filter = ('settlement_choice', 'settled_on')
    search_fields = (
        'allocation__resident__username',
        'allocation__resident__full_name',
    )
