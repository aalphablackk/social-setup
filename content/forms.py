from collections import defaultdict

from django import forms

from brands.models import Brand
from research.models import ResearchFinding
from ai_providers.factory import get_available_providers, get_user_provider_preference
from .models import ContentDraft


class OpenChoiceField(forms.ChoiceField):
    """Render suggested options while accepting user-defined values."""

    def validate(self, value):
        forms.Field.validate(self, value)


class ContentBriefForm(forms.Form):
    brand = forms.ModelChoiceField(
        queryset=Brand.objects.none(),
        required=False,
        empty_label="Independent / no brand",
    )
    research_finding = forms.ModelChoiceField(
        queryset=ResearchFinding.objects.none(),
        required=False,
        empty_label="No research source",
    )
    topic = forms.CharField(max_length=255, required=False)
    DIRECTION_CHOICES = [
        ("", "Let Workbeam explore"),
        ("latest news", "Current industry or news"),
        ("education", "Teach or explain something"),
        ("business growth", "Business growth"),
        ("personal story", "Personal story or lesson"),
        ("motivation", "Practical motivation"),
        ("product/service", "Product or service education"),
        ("thought leadership", "Build authority and thought leadership"),
        ("community", "Start a community conversation"),
        ("custom", "Custom direction…"),
    ]
    direction = OpenChoiceField(choices=DIRECTION_CHOICES, required=False)
    direction_custom = forms.CharField(max_length=120, required=False, label="Describe your direction")
    brief = forms.CharField(required=False, widget=forms.Textarea(attrs={"rows": 3}))
    objective = forms.ChoiceField(choices=ContentDraft.Objective.choices)
    platform = forms.ChoiceField(choices=[
        ("linkedin", "LinkedIn"), ("instagram", "Instagram"),
        ("facebook", "Facebook"), ("x", "X"), ("tiktok", "TikTok"),
    ])
    content_format = forms.ChoiceField(choices=ContentDraft.Format.choices)
    TONE_CHOICES = [
        ("", "Let Workbeam choose"),
        ("conversational", "Conversational and natural"),
        ("professional", "Professional and polished"),
        ("authoritative", "Confident and authoritative"),
        ("educational", "Clear and educational"),
        ("thoughtful", "Thoughtful and reflective"),
        ("storytelling", "Personal storytelling"),
        ("bold", "Bold and opinionated"),
        ("empathetic", "Warm and empathetic"),
        ("persuasive", "Persuasive, not pushy"),
        ("witty", "Witty and playful"),
        ("custom", "Custom tone…"),
    ]
    tone = OpenChoiceField(choices=TONE_CHOICES, required=False)
    tone_custom = forms.CharField(max_length=80, required=False, label="Describe your tone")
    AUDIENCE_CHOICES = [
        ("", "Use brand audience / let Workbeam infer"),
        ("beginners", "Beginners"),
        ("students", "Students"),
        ("content creators", "Content creators"),
        ("freelancers", "Freelancers"),
        ("founders and startup teams", "Founders and startup teams"),
        ("small business owners", "Small business owners"),
        ("working professionals", "Working professionals"),
        ("potential customers", "Potential customers"),
        ("existing customers", "Existing customers"),
        ("custom", "Custom audience…"),
    ]
    audience = OpenChoiceField(choices=AUDIENCE_CHOICES, required=False)
    audience_custom = forms.CharField(
        required=False, widget=forms.Textarea(attrs={"rows": 2}), label="Describe your audience"
    )
    provider = forms.ChoiceField(choices=(), label="AI provider")
    RECOGNITION_CHOICES = [
        ("", "No specific recognition goal"),
        ("practical expertise", "Practical expertise and useful lessons"),
        ("industry authority", "Industry authority and thought leadership"),
        ("trusted advisor", "A trusted advisor for my audience"),
        ("creative perspective", "A distinctive creative perspective"),
        ("technical educator", "A clear technical educator"),
        ("business problem-solver", "A business problem-solver"),
        ("custom", "Custom recognition goal…"),
    ]
    recognition_goal = OpenChoiceField(choices=RECOGNITION_CHOICES, required=False)
    recognition_goal_custom = forms.CharField(
        required=False, widget=forms.Textarea(attrs={"rows": 2}),
        label="Describe your recognition goal",
    )

    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)
        available_providers = get_available_providers()
        self.fields["provider"].choices = list(available_providers.items())
        preference = get_user_provider_preference(user)
        preferred_provider = preference.provider_for("content_package")
        if preferred_provider not in available_providers:
            preferred_provider = next(iter(available_providers), "")
        self.fields["provider"].initial = preferred_provider
        self.fields["provider"].help_text = (
            "Choose the provider for this content package. Your account default and operation overrides are in AI Provider Settings."
        )
        for field in self.fields.values():
            if isinstance(field.widget, forms.Select):
                field.widget.attrs.setdefault("class", "form-select")
            else:
                field.widget.attrs.setdefault("class", "form-control")
        self.fields["brand"].queryset = Brand.objects.filter(
            created_by=user, is_active=True
        )
        findings = ResearchFinding.objects.filter(
            session__created_by=user,
            session__status="completed",
        ).select_related("session", "session__brand")

        selected_brand_id = self.data.get("brand") if self.is_bound else None
        if self.is_bound and selected_brand_id:
            # Accept only a matching active owned brand; malformed ids must not
            # crash queryset construction before normal form validation.
            selected_brand = next(
                (brand for brand in self.fields["brand"].queryset
                 if str(brand.pk) == str(selected_brand_id)), None,
            )
            findings = (
                findings.filter(session__brand=selected_brand)
                if selected_brand else findings.none()
            )
        elif self.is_bound:
            # An explicitly independent draft may only use independent research.
            # Unbound forms still show grouped options so the user can choose a profile first.
            findings = findings.filter(session__brand__isnull=True)

        self.fields["research_finding"].queryset = findings
        grouped = defaultdict(list)
        for finding in findings:
            brand_name = finding.session.brand.name if finding.session.brand_id else "Independent research"
            label = finding.topic or finding.finding[:110]
            grouped[brand_name].append((finding.pk, label))
        self.fields["research_finding"].choices = [
            ("", self.fields["research_finding"].empty_label or "No research source"),
            *[(brand_name, options) for brand_name, options in sorted(grouped.items())],
        ]

    def clean_direction(self):
        return self._clean_custom_choice("direction")

    def clean_audience(self):
        return self._clean_custom_choice("audience")

    def clean_recognition_goal(self):
        return self._clean_custom_choice("recognition_goal")

    def _clean_custom_choice(self, field_name):
        value = self.cleaned_data.get(field_name, "")
        custom = self.data.get(f"{field_name}_custom", "").strip()
        if value == "custom":
            if not custom:
                raise forms.ValidationError(f"Describe your custom {field_name.replace('_', ' ')}.")
            return custom
        return value

    def clean_tone(self):
        tone = self.cleaned_data.get("tone", "")
        custom = self.data.get("tone_custom", "").strip()
        if tone == "custom":
            if not custom:
                raise forms.ValidationError("Describe the custom tone you want.")
            return custom
        return tone
