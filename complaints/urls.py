
from django.urls import path
from . import views

urlpatterns = [
    path(
        'my-complaints/',
        views.resident_complaints,
        name='resident_complaints'
    ),
     path(
        'manage/',
        views.manage_complaints,
        name='manage_complaints'
    ),

    path(
        'manage/<int:complaint_id>/update/',
        views.update_complaint,
        name='update_complaint'
    ),
]
