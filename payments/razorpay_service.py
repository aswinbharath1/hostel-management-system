import razorpay
from django.conf import settings
import uuid
from django.utils import timezone

def get_razorpay_client():
    return razorpay.Client(
        auth=(
            settings.RAZORPAY_KEY_ID,
            settings.RAZORPAY_KEY_SECRET
        )
    )

def create_razorpay_order(amount, fee_id):
    client = get_razorpay_client()

    receipt_id = (
        f"HMS-{timezone.localdate():%Y%m%d}-"
        f"{uuid.uuid4().hex[:8].upper()}"
    )

    order_data = {
        'amount': int(amount * 100),
        'currency': 'INR',
        'receipt': receipt_id,
    }

    order = client.order.create(data=order_data)

    return order