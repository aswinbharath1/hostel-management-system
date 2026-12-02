from decimal import Decimal
from calendar import monthrange

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from allocations.models import Allocation
from payments.models import Fee, Payment
from properties.models import Bed, Building, Floor, Room


User = get_user_model()


class WardenBillGenerationTests(TestCase):
    def setUp(self):
        self.warden = User.objects.create_user(
            username='bill-warden',
            email='bill-warden@example.test',
            password='Test-password-123!',
            role=User.Role.WARDEN,
        )
        self.resident = User.objects.create_user(
            username='bill-resident',
            email='bill-resident@example.test',
            password='Test-password-123!',
            role=User.Role.RESIDENT,
        )
        building = Building.objects.create(name='Bill Test Building')
        floor = Floor.objects.create(building=building, floor_number=1)
        room = Room.objects.create(
            floor=floor,
            room_number='101',
            room_type=Room.RoomType.INDIVIDUAL,
            capacity=1,
        )
        bed = Bed.objects.create(
            room=room,
            bed_number='A',
            monthly_rent=Decimal('10000.00'),
        )
        self.allocation = Allocation.objects.create(
            resident=self.resident,
            bed=bed,
            is_active=True,
        )

    def test_duplicate_bill_generation_preserves_partial_payment(self):
        today = timezone.localdate()
        billing_month = f'{today.year:04d}-{today.month:02d}'
        self.client.force_login(self.warden)
        url = reverse('warden_generate_bills')
        data = {
            'billing_month': billing_month,
            'allocation_ids': [str(self.allocation.id)],
        }

        first_response = self.client.post(url, data)
        self.assertEqual(first_response.status_code, 302)

        period_start = today.replace(day=1)
        fee = Fee.objects.get(
            allocation=self.allocation,
            period_start=period_start,
        )
        self.assertEqual(fee.amount, Decimal('10000.00'))

        Payment.objects.create(
            fee=fee,
            amount=Decimal('5000.00'),
            payment_method=Payment.PaymentMethod.CASH,
            received_by=self.warden,
            notes='Partial payment for duplicate bill regression test',
        )

        second_response = self.client.post(url, data)
        self.assertEqual(second_response.status_code, 302)

        fee.refresh_from_db()
        self.assertEqual(
            Fee.objects.filter(
                allocation=self.allocation,
                period_start=period_start,
            ).count(),
            1,
        )
        self.assertEqual(fee.total_paid, Decimal('5000.00'))
        self.assertEqual(fee.balance, Decimal('5000.00'))
