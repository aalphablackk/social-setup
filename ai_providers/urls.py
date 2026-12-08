from django.urls import path

from . import views

app_name = "ai_providers"

urlpatterns = [
    path("", views.ai_provider_settings, name="settings"),
]
