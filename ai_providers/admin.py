from django.contrib import admin
from .models import AIProviderSettings

# Register your models here.

@admin.register(AIProviderSettings)
class AIProviderSettingsAdmin(admin.ModelAdmin):
    list_display = (
        "default_provider",
        "gemini_enabled",
        "openai_enabled",
    )

    def has_add_permission(self, request):
        return not AIProviderSettings.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False
