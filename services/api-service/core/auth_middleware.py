import requests
from django.conf import settings
from rest_framework.response import Response
from rest_framework import status
from functools import wraps


def get_user_from_token(request):
    """
    Calls auth-service /auth/verify/ with the Bearer token.
    Returns user dict on success, None on failure.
    """
    auth_header = request.headers.get('Authorization', '')
    if not auth_header.startswith('Bearer '):
        return None

    try:
        resp = requests.get(
            f"{settings.AUTH_SERVICE_URL}/auth/verify/",
            headers={'Authorization': auth_header},
            timeout=5
        )
        if resp.status_code == 200:
            return resp.json()
    except requests.exceptions.RequestException:
        pass

    return None


def jwt_required(view_func):
    """
    Decorator — validates JWT via auth-service before running the view.
    Attaches user info to request.user_data.
    """
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        user_data = get_user_from_token(request)
        if not user_data:
            return Response(
                {'error': 'Authentication required'},
                status=status.HTTP_401_UNAUTHORIZED
            )
        request.user_data = user_data
        return view_func(request, *args, **kwargs)
    return wrapper