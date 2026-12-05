from django import forms

from brands.models import Brand
from research.models import ResearchFinding
from .models import ContentDraft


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
    direction = forms.CharField(max_length=120, required=False, help_text="e.g. AI news, practical motivation, business growth")
    brief = forms.CharField(required=False, widget=forms.Textarea(attrs={"rows": 3}))
    objective = forms.ChoiceField(choices=ContentDraft.Objective.choices)
    platform = forms.ChoiceField(choices=[
        ("linkedin", "LinkedIn"), ("instagram", "Instagram"),
        ("facebook", "Facebook"), ("x", "X"), ("tiktok", "TikTok"),
    ])
    content_format = forms.ChoiceField(choices=ContentDraft.Format.choices)
    tone = forms.CharField(max_length=80, required=False)
    audience = forms.CharField(required=False, widget=forms.Textarea(attrs={"rows": 2}))
    recognition_goal = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={"rows": 2}),
        label="What do you want to become known for?",
    )

    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            if isinstance(field.widget, forms.Select):
                field.widget.attrs.setdefault("class", "form-select")
            else:
                field.widget.attrs.setdefault("class", "form-control")
        self.fields["brand"].queryset = Brand.objects.filter(
            created_by=user, is_active=True
        )
        self.fields["research_finding"].queryset = ResearchFinding.objects.filter(
            session__created_by=user,
            session__status="completed",
        ).select_related("session")
