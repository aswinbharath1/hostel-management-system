from decimal import Decimal

from django.contrib.auth.decorators import login_required
from django.db.models import Q, Sum
from django.shortcuts import get_object_or_404, render

from payments.models import Payment, RentAdvance



@login_required
def payment_receipt(request, payment_id):

    payment = get_object_or_404(
        Payment.objects.select_related(
            'fee',
            'fee__allocation',
            'fee__allocation__resident',
            'fee__allocation__bed',
            'fee__allocation__bed__room',
            'received_by'
        ),
        id=payment_id,
        fee__allocation__resident=request.user
    )

    paid_through_this_payment = Payment.objects.filter(
        fee=payment.fee
    ).filter(
        Q(paid_at__lt=payment.paid_at) |
        Q(paid_at=payment.paid_at, id__lte=payment.id)
    ).aggregate(
        total=Sum('amount')
    )['total'] or Decimal('0.00')

    balance_after = max(
        payment.fee.amount - paid_through_this_payment,
        Decimal('0.00')
    )

    context = {
        'payment': payment,
        'balance_after': balance_after,
        'receipt_number': f'HM-R-{payment.id:06d}',
    }

    return render(
        request,
        'payments/payment_receipt.html',
        context,
    )

@login_required
def advance_payment_receipt(request, advance_id):

    advance = get_object_or_404(
        RentAdvance.objects.select_related(
            'allocation',
            'allocation__resident',
            'allocation__bed',
            'allocation__bed__room',
            'received_by'
        ),
        id=advance_id,
        allocation__resident=request.user
    )

    context = {
        'advance': advance,
        'receipt_number': f'HM-A-{advance.id:06d}',
    }

    return render(
        request,
        'payments/advance_receipt.html',
        context,
    )