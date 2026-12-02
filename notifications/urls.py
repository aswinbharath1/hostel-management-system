from django.urls import path
from . import views

urlpatterns = [
    path('unread-count/', views.unread_count, name='notification_unread_count'),
    path('', views.notification_list, name='notification_list'),

    path(
        '<int:notification_id>/open/',
        views.open_notification,
        name='open_notification'
    ),
]