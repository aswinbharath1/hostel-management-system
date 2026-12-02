from django.urls import path
from . import views

app_name = 'stays'

urlpatterns = [
    path('visitors/', views.visitor_list, name='visitor_list'),
    path('visitors/<int:visitor_id>/review/<str:decision>/', views.visitor_review, name='visitor_review'),
    path('visitors/<int:visitor_id>/check-in/', views.visitor_checkin, name='visitor_checkin'),
    path('visitors/<int:visitor_id>/checkout/', views.visitor_checkout, name='visitor_checkout'),
    path('my-visitors/', views.resident_visitor_history, name='resident_visitor_history'),
]
