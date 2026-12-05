from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    initial = True

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ("brands", "0003_brandknowledge_knowledge_type"),
        ("research", "0017_researchrun_tavily_request_count"),
    ]

    operations = [
        migrations.CreateModel(
            name="ContentDraft",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("title", models.CharField(max_length=200)),
                ("topic", models.CharField(max_length=255)),
                ("brief", models.TextField(blank=True)),
                ("objective", models.CharField(choices=[("awareness", "Awareness"), ("engagement", "Engagement"), ("authority", "Build authority"), ("leads", "Generate leads"), ("sales", "Sales"), ("education", "Education"), ("community", "Community")], default="authority", max_length=20)),
                ("platform", models.CharField(default="linkedin", max_length=40)),
                ("content_format", models.CharField(choices=[("carousel", "Carousel + caption"), ("talking_head", "Face-to-camera script"), ("both", "Carousel + talking-head script")], default="both", max_length=20)),
                ("tone", models.CharField(blank=True, max_length=80)),
                ("audience", models.TextField(blank=True)),
                ("recognition_goal", models.TextField(blank=True)),
                ("selected_angle", models.JSONField(blank=True, default=dict)),
                ("package", models.JSONField(blank=True, default=dict)),
                ("status", models.CharField(choices=[("draft", "Draft"), ("approved", "Approved"), ("archived", "Archived")], default="draft", max_length=20)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("brand", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="content_drafts", to="brands.brand")),
                ("owner", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="content_drafts", to=settings.AUTH_USER_MODEL)),
            ],
            options={"ordering": ["-updated_at"]},
        ),
        migrations.CreateModel(
            name="ContentDraftResearchSource",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("draft", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="research_sources", to="content.contentdraft")),
                ("finding", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="content_draft_sources", to="research.researchfinding")),
            ],
            options={"ordering": ["created_at"]},
        ),
        migrations.AddIndex(
            model_name="contentdraft",
            index=models.Index(fields=["owner", "status", "-updated_at"], name="content_owner_status_updated"),
        ),
        migrations.AddConstraint(
            model_name="contentdraftresearchsource",
            constraint=models.UniqueConstraint(fields=("draft", "finding"), name="unique_content_draft_finding"),
        ),
    ]
