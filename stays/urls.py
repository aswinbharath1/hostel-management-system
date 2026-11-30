
from django.urls import path
from . import views

app_name = 'stays'

urlpatterns = [
    path('visitors/',views.visitor_list,name='visitor_list'),
    path('visitors/<int:visitor_id>/checkout/',views.visitor_checkout,name='visitor_checkout'),

    path('my-visitors/',    views.resident_visitor_history,name='resident_visitor_history'),
]
