from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.shortcuts import redirect, render
from django.views.decorators.http import require_http_methods

from .factory import get_user_provider_preference
from .forms import AIProviderPreferenceForm


@login_required
@require_http_methods(["GET", "POST"])
def ai_provider_settings(request):
    preference = get_user_provider_preference(request.user)
    form = AIProviderPreferenceForm(
        request.POST or None,
        user=request.user,
        preference=preference,
    )
    if request.method == "POST" and form.is_valid():
        try:
            form.save()
        except ValidationError as exc:
            form.add_error(None, exc)
        else:
            messages.success(request, "Your AI provider preferences have been saved.")
            return redirect("ai_providers:settings")

    return render(request, "ai_providers/settings.html", {
        "form": form,
        "preference": preference,
        "has_available_providers": bool(form.available_providers or form.available_image_providers),
        "has_available_image_providers": bool(form.available_image_providers),
    })
