from django.contrib import admin
from django.urls import include, path

from dashboard.views import home

urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/", include(("accounts.urls", "accounts"), namespace="accounts")),
    path("", home, name="home"),
    path("brand/", include("brands.urls")),
    path("research/", include("research.urls")),
]
