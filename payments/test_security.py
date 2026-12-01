from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.test import TestCase

from allocations.models import Allocation
from payments.models import Fee, OnlinePaymentOrder
from properties.models import Bed, Building, Floor, Room


User = get_user_model()


class OnlineOrderConstraintTests(TestCase):
    def setUp(self):
        resident = User.objects.create_user(
            username='payment-resident',
            email='payment-resident@example.test',
            password='Test-password-123!',
            role=User.Role.RESIDENT,
        )
        building = Building.objects.create(name='Test Block')
        floor = Floor.objects.create(building=building, floor_number=1)
        room = Room.objects.create(
            floor=floor,
            room_number='T-1',
            room_type=Room.RoomType.SHARED,
            capacity=1,
        )
        bed = Bed.objects.create(
            room=room,
            bed_number='1',
            monthly_rent='1000.00',
        )
        allocation = Allocation.objects.create(
            resident=resident,
            bed=bed,
            is_active=True,
        )
        self.fee = Fee.objects.create(
            allocation=allocation,
            period_start='2026-12-01',
            period_end='2026-12-31',
            amount='1000.00',
            due_date='2026-12-05',
        )

    def test_only_one_created_online_order_per_fee(self):
        OnlinePaymentOrder.objects.create(
            fee=self.fee,
            amount='500.00',
            razorpay_order_id='order_test_1',
            status=OnlinePaymentOrder.Status.CREATED,
        )
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                OnlinePaymentOrder.objects.create(
                    fee=self.fee,
                    amount='500.00',
                    razorpay_order_id='order_test_2',
                    status=OnlinePaymentOrder.Status.CREATED,
                )
