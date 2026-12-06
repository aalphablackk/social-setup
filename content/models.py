from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models


class ContentDraft(models.Model):
    class Objective(models.TextChoices):
        AWARENESS = "awareness", "Awareness"
        ENGAGEMENT = "engagement", "Engagement"
        AUTHORITY = "authority", "Build authority"
        LEADS = "leads", "Generate leads"
        SALES = "sales", "Sales"
        EDUCATION = "education", "Education"
        COMMUNITY = "community", "Community"

    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        APPROVED = "approved", "Approved"
        ARCHIVED = "archived", "Archived"

    class Format(models.TextChoices):
        CAROUSEL = "carousel", "Carousel + caption"
        TALKING_HEAD = "talking_head", "Face-to-camera script"
        BOTH = "both", "Carousel + talking-head script"

    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="content_drafts")
    brand = models.ForeignKey("brands.Brand", on_delete=models.SET_NULL, null=True, blank=True, related_name="content_drafts")
    title = models.CharField(max_length=200)
    topic = models.CharField(max_length=255)
    brief = models.TextField(blank=True)
    objective = models.CharField(max_length=20, choices=Objective.choices, default=Objective.AUTHORITY)
    platform = models.CharField(max_length=40, default="linkedin")
    content_format = models.CharField(max_length=20, choices=Format.choices, default=Format.BOTH)
    tone = models.CharField(max_length=80, blank=True)
    audience = models.TextField(blank=True)
    recognition_goal = models.TextField(blank=True)
    selected_angle = models.JSONField(default=dict, blank=True)
    package = models.JSONField(default=dict, blank=True)
    ai_provider = models.CharField(max_length=20, blank=True)
    ai_model = models.CharField(max_length=120, blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.DRAFT)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]
        indexes = [models.Index(fields=["owner", "status", "-updated_at"], name="content_owner_status_updated")]

    def clean(self):
        super().clean()
        if self.brand_id and self.owner_id and self.brand.created_by_id != self.owner_id:
            raise ValidationError({"brand": "Choose a brand that belongs to you."})

    def __str__(self):
        return self.title


class ContentDraftResearchSource(models.Model):
    draft = models.ForeignKey(ContentDraft, on_delete=models.CASCADE, related_name="research_sources")
    finding = models.ForeignKey("research.ResearchFinding", on_delete=models.CASCADE, related_name="content_draft_sources")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]
        constraints = [models.UniqueConstraint(fields=["draft", "finding"], name="unique_content_draft_finding")]

    def clean(self):
        super().clean()
        if self.draft_id and self.finding_id and self.finding.session.created_by_id != self.draft.owner_id:
            raise ValidationError("Research finding must belong to the draft owner.")


class ContentGenerationJob(models.Model):
    class Status(models.TextChoices):
        QUEUED = "queued", "Queued"
        RUNNING = "running", "Running"
        COMPLETED = "completed", "Completed"
        FAILED = "failed", "Failed"

    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="content_generation_jobs")
    payload = models.JSONField()
    provider_name = models.CharField(max_length=20, blank=True)
    model_name = models.CharField(max_length=120, blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.QUEUED, db_index=True)
    draft = models.ForeignKey(ContentDraft, on_delete=models.SET_NULL, null=True, blank=True, related_name="generation_jobs")
    task_id = models.CharField(max_length=64, blank=True)
    attempt_count = models.PositiveSmallIntegerField(default=0)
    error_message = models.CharField(max_length=500, blank=True)
    last_activity_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["status", "last_activity_at"], name="content_job_status_activity")]
