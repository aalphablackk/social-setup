from django import forms
from django.core.exceptions import ValidationError

from .factory import (
    get_available_providers, get_available_image_providers,
    get_automatic_free_image_providers,
)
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
        self.available_image_providers = get_available_image_providers()
        provider_choices = list(self.available_providers.items())
        image_provider_choices = list(self.available_image_providers.items())
        default_choices = provider_choices or [
            (preference.default_provider, preference.default_provider.title())
        ]

        self.fields["default_provider"] = forms.ChoiceField(
            label="Default AI provider",
            choices=default_choices,
            required=False,
            widget=forms.Select(attrs={"class": "form-select"}),
            initial=preference.default_provider,
        )
        free_image_available = bool(get_automatic_free_image_providers())
        image_default_choices = []
        if free_image_available or preference.default_image_provider == "auto_free":
            image_default_choices.append(("auto_free", "Automatic (free providers only)"))
        image_default_choices.extend(image_provider_choices)
        if preference.default_image_provider not in {value for value, _label in image_default_choices}:
            image_default_choices.append((
                preference.default_image_provider,
                f"Current selection ({preference.default_image_provider})",
            ))
        self.fields["default_image_provider"] = forms.ChoiceField(
            label="Default image provider",
            choices=image_default_choices,
            required=False,
            widget=forms.Select(attrs={"class": "form-select"}),
            initial=preference.default_image_provider,
        )
        override_choices = [("", "Use account default"), *provider_choices]
        for operation, (field_name, label) in OPERATION_FIELDS.items():
            if operation == "carousel_visuals":
                continue
            self.fields[field_name] = forms.ChoiceField(
                label=label,
                choices=override_choices,
                required=False,
                widget=forms.Select(attrs={"class": "form-select"}),
                initial=preference.operation_overrides.get(operation, ""),
            )
        self.fields["provider_carousel_visuals"] = forms.ChoiceField(
            label="Carousel visuals",
            choices=[
                ("", "Use default image provider"),
                *([("auto_free", "Automatic (free providers only)")]
                  if free_image_available or preference.image_operation_overrides.get("carousel_visuals") == "auto_free"
                  else []),
                *image_provider_choices,
            ],
            required=False,
            widget=forms.Select(attrs={"class": "form-select"}),
            initial=preference.image_operation_overrides.get("carousel_visuals", ""),
        )

    def save(self):
        if not self.is_valid():
            raise ValueError("Cannot save an invalid AI provider preference form.")
        if not self.available_providers and not self.available_image_providers:
            raise ValidationError(
                "No AI provider is currently enabled and configured. Contact the administrator."
            )

        if self.cleaned_data.get("default_provider"):
            self.preference.default_provider = self.cleaned_data["default_provider"]
        if self.cleaned_data.get("default_image_provider"):
            self.preference.default_image_provider = self.cleaned_data["default_image_provider"]
        overrides = {}
        for operation, (field_name, _label) in OPERATION_FIELDS.items():
            if operation == "carousel_visuals":
                continue
            provider = self.cleaned_data[field_name]
            if provider:
                overrides[operation] = provider
        self.preference.operation_overrides = overrides
        if "provider_carousel_visuals" in self.data:
            image_override = self.cleaned_data["provider_carousel_visuals"]
            self.preference.image_operation_overrides = (
                {"carousel_visuals": image_override} if image_override else {}
            )
        self.preference.save()
        return self.preference
