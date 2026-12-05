from django.contrib import admin

from .models import ContentDraft, ContentDraftResearchSource


class ContentDraftResearchSourceInline(admin.TabularInline):
    model = ContentDraftResearchSource
    extra = 0


@admin.register(ContentDraft)
class ContentDraftAdmin(admin.ModelAdmin):
    list_display = ("title", "owner", "brand", "status", "platform", "updated_at")
    list_filter = ("status", "platform", "objective", "content_format")
    search_fields = ("title", "topic", "owner__email", "owner__username")
    inlines = [ContentDraftResearchSourceInline]
