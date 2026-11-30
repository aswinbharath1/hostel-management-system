
from django.urls import path

from . import views

app_name = 'notices'

urlpatterns = [
    path('', views.notices_list, name='notices_list'),

    path('<int:notice_id>/', views.notice_detail, name='notice_detail'),

    path('manage/', views.notice_manage, name='notice_manage'),

    path('create/', views.notice_create, name='notice_create'),

    path('<int:notice_id>/edit/', views.notice_edit, name='notice_edit'),

    path('<int:notice_id>/delete/', views.notice_delete, name='notice_delete'),
]
