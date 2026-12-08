import logging
from uuid import uuid4

from django.utils.text import slugify

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models.signals import pre_delete
from django.dispatch import receiver


logger = logging.getLogger(__name__)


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
        if not self.draft_id or not self.finding_id:
            return

        session = self.finding.session
        if session.created_by_id != self.draft.owner_id:
            raise ValidationError("Research finding must belong to the draft owner.")
        if session.status != "completed":
            raise ValidationError("Only findings from completed research sessions can be attached.")
        if session.brand_id != self.draft.brand_id:
            raise ValidationError(
                "Research finding must belong to the same brand context as the content draft."
            )

    def save(self, *args, **kwargs):
        # QuerySet.create() and ordinary save() do not call Model.clean().
        # Enforce ownership and profile isolation for every normal model write.
        self.full_clean()
        return super().save(*args, **kwargs)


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



def carousel_asset_upload_to(instance, filename):
    """Keep generated slide assets separated by owner and draft."""
    asset_label = slugify(filename.rsplit("/", 1)[-1].rsplit(".", 1)[0])[:50] or "asset"
    return (
        f"content/carousels/{instance.draft.owner_id}/{instance.draft_id}/"
        f"slide-{instance.slide_number}/{asset_label}-{uuid4().hex}.png"
    )


class CarouselVisualJob(models.Model):
    class ArtDirection(models.TextChoices):
        EDITORIAL = "editorial", "Editorial photography"
        MINIMAL = "minimal", "Minimal and clean"
        BOLD = "bold", "Bold graphic illustration"
        WARM = "warm", "Warm lifestyle photography"
        ABSTRACT = "abstract", "Abstract 3D forms"

    class Status(models.TextChoices):
        QUEUED = "queued", "Queued"
        RUNNING = "running", "Running"
        COMPLETED = "completed", "Completed"
        PARTIAL = "partial", "Partially completed"
        FAILED = "failed", "Failed"

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="carousel_visual_jobs",
    )
    draft = models.ForeignKey(
        ContentDraft,
        on_delete=models.CASCADE,
        related_name="visual_jobs",
    )
    provider_name = models.CharField(max_length=20)
    model_name = models.CharField(max_length=120)
    art_direction = models.CharField(max_length=30, choices=ArtDirection.choices, default=ArtDirection.EDITORIAL)
    slide_numbers = models.JSONField(default=list)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.QUEUED, db_index=True)
    task_id = models.CharField(max_length=64, blank=True)
    attempt_count = models.PositiveSmallIntegerField(default=0)
    error_message = models.CharField(max_length=500, blank=True)
    last_activity_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["status", "last_activity_at"], name="carousel_job_status_activity"),
        ]

    def clean(self):
        super().clean()
        if self.draft_id and self.owner_id and self.draft.owner_id != self.owner_id:
            raise ValidationError({"draft": "The visual job owner must own the content draft."})
        if not isinstance(self.slide_numbers, list) or not self.slide_numbers:
            raise ValidationError({"slide_numbers": "Select at least one carousel slide."})
        slide_count = len(self.draft.package.get("carousel", [])) if self.draft_id else 0
        if any(
            not isinstance(number, int) or isinstance(number, bool) or number < 1 or number > slide_count
            for number in self.slide_numbers
        ):
            raise ValidationError({"slide_numbers": "One or more selected slide numbers are invalid."})
        if len(set(self.slide_numbers)) != len(self.slide_numbers):
            raise ValidationError({"slide_numbers": "Slide numbers must be unique."})

    def __str__(self):
        return f"Visual job for {self.draft} ({self.status})"


class CarouselSlideAsset(models.Model):
    class Status(models.TextChoices):
        READY = "ready", "Ready"
        FAILED = "failed", "Failed"

    draft = models.ForeignKey(
        ContentDraft,
        on_delete=models.CASCADE,
        related_name="carousel_assets",
    )
    job = models.ForeignKey(
        CarouselVisualJob,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="assets",
    )
    slide_number = models.PositiveSmallIntegerField()
    background_image = models.ImageField(upload_to=carousel_asset_upload_to, blank=True)
    image = models.ImageField(upload_to=carousel_asset_upload_to, blank=True)
    provider_name = models.CharField(max_length=20, blank=True)
    model_name = models.CharField(max_length=120, blank=True)
    art_direction = models.CharField(max_length=30, choices=CarouselVisualJob.ArtDirection.choices, default=CarouselVisualJob.ArtDirection.EDITORIAL)
    prompt_version = models.CharField(max_length=32, default="carousel-visual-v1")
    prompt_hash = models.CharField(max_length=64, blank=True)
    width = models.PositiveIntegerField(default=1080)
    height = models.PositiveIntegerField(default=1350)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.READY)
    is_stale = models.BooleanField(default=False)
    error_message = models.CharField(max_length=500, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["slide_number"]
        constraints = [
            models.UniqueConstraint(fields=["draft", "slide_number"], name="unique_carousel_draft_slide_asset"),
        ]

    def clean(self):
        super().clean()
        if self.draft_id:
            slides = self.draft.package.get("carousel", [])
            if self.slide_number < 1 or self.slide_number > len(slides):
                raise ValidationError({"slide_number": "The selected carousel slide does not exist."})
        if self.job_id and self.draft_id and self.job.draft_id != self.draft_id:
            raise ValidationError({"job": "The visual job must belong to the same content draft."})

    def __str__(self):
        return f"{self.draft} — slide {self.slide_number}"



@receiver(pre_delete, sender=CarouselSlideAsset)
def delete_carousel_slide_asset_files(sender, instance, **kwargs):
    """Remove both source and composed images on direct or cascading deletion."""
    for field_name in ("image", "background_image"):
        stored_file = getattr(instance, field_name)
        if stored_file:
            try:
                stored_file.delete(save=False)
            except Exception:
                logger.exception(
                    "Could not delete stored carousel file for asset=%s field=%s.",
                    instance.pk,
                    field_name,
                )
