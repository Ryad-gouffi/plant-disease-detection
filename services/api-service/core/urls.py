from django.urls import path
from .views import (
    health_check,
    diagnosis_list,
    diagnosis_detail,
    diagnosis_result_callback,
)

urlpatterns = [
    path('health/', health_check),
    path('diagnoses/', diagnosis_list),
    path('diagnoses/<int:pk>/', diagnosis_detail),
    path('diagnoses/result/', diagnosis_result_callback),   # called by DL worker
]