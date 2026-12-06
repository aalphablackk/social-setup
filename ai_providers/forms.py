from django import forms
from django.core.exceptions import ValidationError

from .factory import get_available_providers
from .models import AIProviderPreference


OPERATION_FIELDS = {
    "ideas": ("provider_ideas", "Idea discovery"),
    "carousel": ("provider_carousel", "Carousel copy"),
    "caption": ("provider_caption", "Caption"),
    "hashtags": ("provider_hashtags", "Hashtag suggestions"),
    "talking_head": ("provider_talking_head", "Talking-head script"),
    "ai_editing": ("provider_ai_editing", "AI-assisted editing"),
    "carousel_visuals": ("provider_carousel_visuals", "Carousel visuals"),
    "content_package": ("provider_content_package", "Full content package"),
}


class AIProviderPreferenceForm(forms.Form):
    def __init__(self, *args, user, preference, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user
        self.preference = preference
        self.available_providers = get_available_providers()
        provider_choices = list(self.available_providers.items())
        default_choices = provider_choices or [
            (preference.default_provider, preference.default_provider.title())
        ]

        self.fields["default_provider"] = forms.ChoiceField(
            label="Default AI provider",
            choices=default_choices,
            required=bool(provider_choices),
            widget=forms.Select(attrs={"class": "form-select"}),
            initial=preference.default_provider,
        )
        override_choices = [("", "Use account default"), *provider_choices]
        for operation, (field_name, label) in OPERATION_FIELDS.items():
            self.fields[field_name] = forms.ChoiceField(
                label=label,
                choices=override_choices,
                required=False,
                widget=forms.Select(attrs={"class": "form-select"}),
                initial=preference.operation_overrides.get(operation, ""),
            )

    def save(self):
        if not self.is_valid():
            raise ValueError("Cannot save an invalid AI provider preference form.")
        if not self.available_providers:
            raise ValidationError(
                "No AI provider is currently enabled and configured. Contact the administrator."
            )

        self.preference.default_provider = self.cleaned_data["default_provider"]
        overrides = {}
        for operation, (field_name, _label) in OPERATION_FIELDS.items():
            provider = self.cleaned_data[field_name]
            if provider:
                overrides[operation] = provider
        self.preference.operation_overrides = overrides
        self.preference.save()
        return self.preference
