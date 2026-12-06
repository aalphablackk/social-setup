from django.urls import path

from . import views
from . import job_views

app_name = "content"

urlpatterns = [
    path("", views.content_home, name="home"),
    path("create/", job_views.content_create, name="create"),
    path("jobs/<int:pk>/", job_views.content_generation_status, name="generation_status"),
    path("jobs/<int:pk>/status/", job_views.content_generation_poll, name="generation_poll"),
    path("<int:pk>/", views.content_detail, name="detail"),
    path("<int:pk>/edit/", views.content_edit, name="edit"),
    path("<int:pk>/save/", views.content_update, name="update"),
    path("<int:pk>/regenerate/<str:section>/", views.content_regenerate, name="regenerate"),
    path("<int:pk>/select-angle/", views.content_select_angle, name="select_angle"),
    path("<int:pk>/status/<str:status>/", views.content_status, name="status"),
    path("<int:pk>/duplicate/", views.content_duplicate, name="duplicate"),
    path("<int:pk>/delete/", views.content_delete, name="delete"),
]
