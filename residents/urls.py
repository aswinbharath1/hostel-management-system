from django.urls import path
from . import views
from payments.views import payment_receipt,advance_payment_receipt


urlpatterns = [
    path('dashboard/', views.resident_dashboard, name='resident_dashboard'),
    path('attendance/', views.resident_attendance, name='resident_attendance'),
    path('profile/', views.resident_profile, name='resident_profile'),
    path(    'accommodation-request/',    views.accommodation_request,    name='resident_accommodation_request'),
    path(    'rent-payments/',    views.resident_rent_payments,    name='resident_rent_payments'),
    path('payment/<int:payment_id>/receipt/',payment_receipt,name='resident_payment_receipt'),  
    path( 'advance/<int:advance_id>/receipt/', advance_payment_receipt,name='resident_advance_receipt'),
    path('my-room/', views.resident_my_room, name='resident_my_room'),
    path('stay-details/', views.resident_stay_details, name='resident_stay_details'),
    path('vacate-request/', views.resident_vacate_request, name='resident_vacate_request'),


]