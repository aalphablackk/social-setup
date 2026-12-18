from django.contrib import admin

from .models import (
    ResearchFinding, ResearchItem, ResearchSession, ResearchSource,
    ResearchRun, ResearchRunItem,
)


@admin.register(ResearchSession)
class ResearchSessionAdmin(admin.ModelAdmin):
    list_display = ("title", "brand", "mode", "status", "updated_at")
    list_filter = ("mode", "status", "depth", "updated_at")
    search_fields = (
        "title", "research_brief", "brand__name",
        "created_by__username", "created_by__email",
    )
    readonly_fields = ("created_at", "updated_at")
    date_hierarchy = "updated_at"


@admin.register(ResearchSource)
class ResearchSourceAdmin(admin.ModelAdmin):
    list_display = ("name", "source_type", "session", "is_active", "created_at")
    list_filter = ("source_type", "is_active", "created_at")
    search_fields = ("name", "url", "session__title")
    readonly_fields = ("created_at",)
    date_hierarchy = "created_at"


@admin.register(ResearchItem)
class ResearchItemAdmin(admin.ModelAdmin):
    list_display = ("title", "source", "published_at", "collected_at")
    list_filter = ("source__source_type", "collected_at")
    search_fields = ("title", "url", "raw_content", "source__name")
    readonly_fields = ("collected_at",)
    date_hierarchy = "collected_at"


@admin.register(ResearchFinding)
class ResearchFindingAdmin(admin.ModelAdmin):
    list_display = (
        "topic", "finding_type", "confidence", "importance", "session",
        "run", "supporting_source_count", "created_at",
    )
    list_filter = (
        "finding_type", "confidence", "importance", "session__depth", "created_at",
    )
    search_fields = (
        "topic", "finding", "audience", "evidence",
        "session__title", "run__id",
    )
    readonly_fields = ("created_at", "updated_at", "supporting_source_count")
    filter_horizontal = ("supporting_items",)
    date_hierarchy = "created_at"

    @admin.display(description="Supporting sources")
    def supporting_source_count(self, obj):
        return obj.supporting_items.count()


@admin.register(ResearchRun)
class ResearchRunAdmin(admin.ModelAdmin):
    list_display = (
        "id", "session", "depth", "status", "stage", "search_count",
        "tavily_request_count", "result_count", "attempt_count",
        "last_activity_at", "created_at", "completed_at",
    )
    list_filter = ("depth", "status", "stage", "created_at")
    search_fields = (
        "session__title", "session__research_brief", "task_id", "error_message",
    )
    readonly_fields = (
        "created_at", "started_at", "completed_at", "last_activity_at",
        "collection_status", "queries", "completed_queries", "search_count",
        "tavily_request_count", "result_count", "task_id", "attempt_count",
        "error_message",
    )
    date_hierarchy = "created_at"


@admin.register(ResearchRunItem)
class ResearchRunItemAdmin(admin.ModelAdmin):
    list_display = ("run", "item", "created_at")
    search_fields = ("run__session__title", "item__title")
    readonly_fields = ("created_at",)
    date_hierarchy = "created_at"
