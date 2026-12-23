from django.urls import path

from . import views
from . import job_views
from . import visual_views
from . import document_views

app_name = "content"

urlpatterns = [
    path("", views.content_home, name="home"),
    path("create/", job_views.content_create, name="create"),
    path("jobs/<int:pk>/", job_views.content_generation_status, name="generation_status"),
    path("jobs/<int:pk>/status/", job_views.content_generation_poll, name="generation_poll"),
    path("<int:pk>/visuals/", visual_views.content_visual_studio, name="visual_studio"),
    path("<int:pk>/visuals/<int:slide_number>/download/", visual_views.content_download_visual, name="download_visual"),
    path("<int:pk>/visuals/generate/", visual_views.content_generate_visuals, name="generate_visuals"),
    path("<int:pk>/visuals/<int:slide_number>/regenerate/", visual_views.content_regenerate_visual, name="regenerate_visual"),
    path("<int:pk>/visuals/<int:slide_number>/remove/", visual_views.content_remove_visual, name="remove_visual"),
    path("<int:pk>/visuals/<int:slide_number>/replace/", visual_views.content_replace_visual, name="replace_visual"),
    path("<int:pk>/visuals/recompose/", visual_views.content_recompose_visuals, name="recompose_visuals"),
    path("<int:pk>/visuals/export/", visual_views.content_export_visuals, name="export_visuals"),
    path("visual-jobs/<int:pk>/status/", visual_views.content_visual_job_poll, name="visual_job_poll"),
    path("<int:pk>/document/", document_views.content_download_document, name="download_document"),
    path("<int:pk>/", views.content_detail, name="detail"),
    path("<int:pk>/edit/", views.content_edit, name="edit"),
    path("<int:pk>/save/", views.content_update, name="update"),
    path("<int:pk>/regenerate/<str:section>/", views.content_regenerate, name="regenerate"),
    path("<int:pk>/select-angle/", views.content_select_angle, name="select_angle"),
    path("<int:pk>/status/<str:status>/", views.content_status, name="status"),
    path("<int:pk>/duplicate/", views.content_duplicate, name="duplicate"),
    path("<int:pk>/delete/", views.content_delete, name="delete"),
]
