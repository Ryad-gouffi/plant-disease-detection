from django.urls import path
from .views import (
    RegisterView, LoginView, LogoutView,
    VerifyTokenView, RefreshTokenView, MeView,
    health_check,
)

urlpatterns = [
    path('health/', health_check),              # ← Consul hits this
    path('register/', RegisterView.as_view()),
    path('login/', LoginView.as_view()),
    path('logout/', LogoutView.as_view()),
    path('verify/', VerifyTokenView.as_view()),
    path('token/refresh/', RefreshTokenView.as_view()),
    path('me/', MeView.as_view()),
]