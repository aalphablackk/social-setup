from django.contrib.auth import login
from django.shortcuts import redirect, render
from django.views.decorators.http import require_http_methods

from .forms import RegistrationForm


@require_http_methods(["GET", "POST"])
def register(request):
    if request.user.is_authenticated:
        return redirect("home")

    if request.method == "POST":
        form = RegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect("home")
    else:
        form = RegistrationForm()

    return render(request, "registration/register.html", {"form": form})


from django.http import JsonResponse
from django.views.decorators.http import require_GET


@require_GET
def session_keepalive(request):
    """Refresh an authenticated browser session without navigating the page.

    This endpoint intentionally returns JSON 401 instead of redirecting to the
    login page so background keep-alive requests never cause surprise navigation.
    SESSION_SAVE_EVERY_REQUEST refreshes the sliding expiry for authenticated users.
    """
    if not request.user.is_authenticated:
        response = JsonResponse(
            {"authenticated": False, "message": "Authentication required."},
            status=401,
        )
        response["Cache-Control"] = "no-store, private"
        return response

    response = JsonResponse({"authenticated": True})
    response["Cache-Control"] = "no-store, private"
    response["Vary"] = "Cookie"
    return response
