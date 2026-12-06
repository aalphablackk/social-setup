from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion
import content.models


class Migration(migrations.Migration):

    dependencies = [
        ("content", "0003_content_provider_metadata"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="CarouselVisualJob",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("provider_name", models.CharField(max_length=20)),
                ("model_name", models.CharField(max_length=120)),
                ("art_direction", models.CharField(choices=[("editorial", "Editorial photography"), ("minimal", "Minimal and clean"), ("bold", "Bold graphic illustration"), ("warm", "Warm lifestyle photography"), ("abstract", "Abstract 3D forms")], default="editorial", max_length=30)),
                ("slide_numbers", models.JSONField(default=list)),
                ("status", models.CharField(choices=[("queued", "Queued"), ("running", "Running"), ("completed", "Completed"), ("partial", "Partially completed"), ("failed", "Failed")], db_index=True, default="queued", max_length=20)),
                ("task_id", models.CharField(blank=True, max_length=64)),
                ("attempt_count", models.PositiveSmallIntegerField(default=0)),
                ("error_message", models.CharField(blank=True, max_length=500)),
                ("last_activity_at", models.DateTimeField(blank=True, null=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("started_at", models.DateTimeField(blank=True, null=True)),
                ("completed_at", models.DateTimeField(blank=True, null=True)),
                ("draft", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="visual_jobs", to="content.contentdraft")),
                ("owner", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="carousel_visual_jobs", to=settings.AUTH_USER_MODEL)),
            ],
            options={
                "ordering": ["-created_at"],
                "indexes": [models.Index(fields=["status", "last_activity_at"], name="carousel_job_status_activity")],
            },
        ),
        migrations.CreateModel(
            name="CarouselSlideAsset",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("slide_number", models.PositiveSmallIntegerField()),
                ("background_image", models.ImageField(blank=True, upload_to=content.models.carousel_asset_upload_to)),
                ("image", models.ImageField(blank=True, upload_to=content.models.carousel_asset_upload_to)),
                ("provider_name", models.CharField(blank=True, max_length=20)),
                ("model_name", models.CharField(blank=True, max_length=120)),
                ("art_direction", models.CharField(choices=[("editorial", "Editorial photography"), ("minimal", "Minimal and clean"), ("bold", "Bold graphic illustration"), ("warm", "Warm lifestyle photography"), ("abstract", "Abstract 3D forms")], default="editorial", max_length=30)),
                ("prompt_version", models.CharField(default="carousel-visual-v1", max_length=32)),
                ("prompt_hash", models.CharField(blank=True, max_length=64)),
                ("width", models.PositiveIntegerField(default=1080)),
                ("height", models.PositiveIntegerField(default=1350)),
                ("status", models.CharField(choices=[("ready", "Ready"), ("failed", "Failed")], default="ready", max_length=20)),
                ("is_stale", models.BooleanField(default=False)),
                ("error_message", models.CharField(blank=True, max_length=500)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("draft", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="carousel_assets", to="content.contentdraft")),
                ("job", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="assets", to="content.carouselvisualjob")),
            ],
            options={
                "ordering": ["slide_number"],
            },
        ),
        migrations.AddConstraint(
            model_name="carouselslideasset",
            constraint=models.UniqueConstraint(fields=("draft", "slide_number"), name="unique_carousel_draft_slide_asset"),
        ),
    ]
