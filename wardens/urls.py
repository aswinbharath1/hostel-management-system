from django.urls import path
from . import views
from .reports import warden_reports

urlpatterns = [
    path('reports/', warden_reports, name='warden_reports'),
    path('attendance/', views.attendance_register, name='warden_attendance'),
    path('dashboard/', views.warden_dashboard, name='warden_dashboard'),
    path('residents/', views.resident_list, name='warden_resident_list'),
    path('residents/<int:resident_id>/',views.resident_detail,name='warden_resident_detail'),
    path('allocations/',views.allocation_list,name='warden_allocation_list'),
    path('allocations/allocate/',views.allocate_bed,name='warden_allocate_bed'),
    path('allocations/<int:allocation_id>/vacate/',views.vacate_bed,name='warden_vacate_bed'),
    path('vacate-requests/', views.vacate_request_list, name='warden_vacate_requests'),
    path('vacate-requests/<int:request_id>/review/', views.review_vacate_request, name='warden_review_vacate_request'),
    path('rooms/', views.room_list, name='warden_room_list'),
    path('rooms/<int:room_id>/',views.room_detail,name='warden_room_detail'),
    path('accommodation-requests/',views.accommodation_request_list,name='warden_accommodation_requests'),
    path('accommodation-requests/<int:request_id>/',views.accommodation_request_detail,name='warden_accommodation_request_detail'),
    path('accommodation-requests/<int:request_id>/review/',views.review_accommodation_request,name='warden_review_accommodation_request'),
    path('payments/', views.payment_list, name='warden_payment_list'),
    path('payments/generate/', views.generate_bills, name='warden_generate_bills'),
    path('payments/<int:fee_id>/record/',views.record_payment,name='warden_record_payment'),
    path('resident/payments/<int:fee_id>/checkout/',views.create_payment_order,name='resident_create_payment_order'   ),
    path('resident/payments/verify/',views.verify_razorpay_payment,name='resident_verify_payment'),
    path('check-in/<int:allocation_id>/',views.check_in_resident,name='check_in_resident'),
    path('allocation-history/',views.allocation_history,name='warden_allocation_history' ),







]