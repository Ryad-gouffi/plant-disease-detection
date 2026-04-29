import requests
from django.shortcuts import render, redirect
from django.conf import settings
from django.contrib import messages


# ── Helpers ────────────────────────────────────────────────────────────

def get_token(request):
    return request.session.get('access_token')


def auth_headers(request):
    return {'Authorization': f"Bearer {get_token(request)}"}


def login_required_view(view_func):
    from functools import wraps
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not get_token(request):
            return redirect('login')
        return view_func(request, *args, **kwargs)
    return wrapper


# ── Auth views ─────────────────────────────────────────────────────────

def login_view(request):
    if get_token(request):
        return redirect('dashboard')

    if request.method == 'POST':
        email = request.POST.get('email')
        password = request.POST.get('password')

        try:
            resp = requests.post(
                f"{settings.AUTH_SERVICE_URL}/auth/login/",
                json={'email': email, 'password': password},
                timeout=5
            )
            if resp.status_code == 200:
                data = resp.json()
                request.session['access_token'] = data['tokens']['access']
                request.session['refresh_token'] = data['tokens']['refresh']
                request.session['user'] = data['user']
                return redirect('dashboard')
            else:
                messages.error(request, 'Invalid email or password.')
        except requests.exceptions.RequestException:
            messages.error(request, 'Auth service unavailable. Try again later.')

    return render(request, 'login.html')


def register_view(request):
    if get_token(request):
        return redirect('dashboard')

    if request.method == 'POST':
        payload = {
            'email': request.POST.get('email'),
            'password': request.POST.get('password'),
            'first_name': request.POST.get('first_name'),
            'last_name': request.POST.get('last_name'),
            'role': 'user',
        }
        try:
            resp = requests.post(
                f"{settings.AUTH_SERVICE_URL}/auth/register/",
                json=payload,
                timeout=5
            )
            if resp.status_code == 201:
                data = resp.json()
                request.session['access_token'] = data['tokens']['access']
                request.session['refresh_token'] = data['tokens']['refresh']
                request.session['user'] = data['user']
                return redirect('dashboard')
            else:
                errors = resp.json()
                for field, msgs in errors.items():
                    messages.error(request, f"{field}: {msgs[0] if isinstance(msgs, list) else msgs}")
        except requests.exceptions.RequestException:
            messages.error(request, 'Auth service unavailable. Try again later.')

    return render(request, 'register.html')


def logout_view(request):
    refresh_token = request.session.get('refresh_token')
    if refresh_token:
        try:
            requests.post(
                f"{settings.AUTH_SERVICE_URL}/auth/logout/",
                json={'refresh': refresh_token},
                headers=auth_headers(request),
                timeout=5
            )
        except requests.exceptions.RequestException:
            pass
    request.session.flush()
    return redirect('login')


# ── Dashboard ──────────────────────────────────────────────────────────

@login_required_view
def dashboard_view(request):
    user = request.session.get('user', {})
    diagnoses = []

    try:
        resp = requests.get(
            f"{settings.API_SERVICE_URL}/api/diagnoses/",
            headers=auth_headers(request),
            timeout=5
        )
        if resp.status_code == 200:
            diagnoses = resp.json()
        elif resp.status_code == 401:
            request.session.flush()
            return redirect('login')
    except requests.exceptions.RequestException:
        messages.error(request, 'Could not load diagnoses.')

    return render(request, 'dashboard.html', {
        'user': user,
        'diagnoses': diagnoses,
    })


# ── Diagnosis upload ───────────────────────────────────────────────────

@login_required_view
def diagnosis_upload_view(request):
    if request.method == 'POST':
        image = request.FILES.get('image')
        if not image:
            messages.error(request, 'Please select an image.')
            return render(request, 'diagnosis.html')

        try:
            resp = requests.post(
                f"{settings.API_SERVICE_URL}/api/diagnoses/",
                headers=auth_headers(request),
                files={'image': (image.name, image.read(), image.content_type)},
                timeout=10
            )
            if resp.status_code == 201:
                diagnosis_id = resp.json()['id']
                return redirect('diagnosis_result', pk=diagnosis_id)
            else:
                messages.error(request, 'Failed to submit image.')
        except requests.exceptions.RequestException:
            messages.error(request, 'API service unavailable.')

    return render(request, 'diagnosis.html')


@login_required_view
def diagnosis_result_view(request, pk):
    try:
        resp = requests.get(
            f"{settings.API_SERVICE_URL}/api/diagnoses/{pk}/",
            headers=auth_headers(request),
            timeout=5
        )
        if resp.status_code == 200:
            diagnosis = resp.json()
        elif resp.status_code == 404:
            messages.error(request, 'Diagnosis not found.')
            return redirect('dashboard')
        else:
            messages.error(request, 'Could not load result.')
            return redirect('dashboard')
    except requests.exceptions.RequestException:
        messages.error(request, 'API service unavailable.')
        return redirect('dashboard')

    return render(request, 'diagnosis.html', {'diagnosis': diagnosis})