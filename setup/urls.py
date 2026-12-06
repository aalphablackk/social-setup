from django.contrib import admin
from django.urls import include, path

from dashboard.views import home, landing

urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/", include(("accounts.urls", "accounts"), namespace="accounts")),
    path("", landing, name="landing"),
    path("app/", home, name="home"),
    path("brand/", include("brands.urls")),
    path("research/", include("research.urls")),
    path("content/", include("content.urls")),
    path("settings/ai/", include("ai_providers.urls")),
]
