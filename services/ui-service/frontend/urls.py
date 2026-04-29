from django.urls import path
from .views import (
    login_view, register_view, logout_view,
    dashboard_view, diagnosis_upload_view, diagnosis_result_view,
)

urlpatterns = [
    path('', dashboard_view, name='dashboard'),
    path('login/', login_view, name='login'),
    path('register/', register_view, name='register'),
    path('logout/', logout_view, name='logout'),
    path('diagnose/', diagnosis_upload_view, name='diagnose'),
    path('diagnose/<int:pk>/', diagnosis_result_view, name='diagnosis_result'),
]