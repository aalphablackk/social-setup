from django import forms

from .models import Brand, BrandKnowledge


class BrandForm(forms.ModelForm):
    """Collect the core brand profile without making optional context mandatory."""

    INDUSTRY_CHOICES = [
        ("", "Choose an industry"),
        ("technology", "Technology"),
        ("beauty", "Beauty & Skincare"),
        ("fashion", "Fashion"),
        ("food", "Food & Beverage"),
        ("education", "Education"),
        ("finance", "Finance"),
        ("health", "Health & Wellness"),
        ("real_estate", "Real Estate"),
        ("ecommerce", "E-commerce"),
        ("entertainment", "Entertainment"),
        ("professional_services", "Professional Services"),
        ("travel", "Travel"),
        ("other", "Other"),
    ]

    AUDIENCE_CHOICES = [
        ("Individuals", "Individuals"),
        ("Businesses", "Businesses"),
        ("Developers", "Developers"),
        ("Creators", "Creators"),
        ("Students", "Students"),
        ("Professionals", "Professionals"),
        ("Entrepreneurs", "Entrepreneurs"),
        ("Parents", "Parents"),
        ("Beginners", "Beginners"),
        ("Experts", "Experts"),
        ("Other", "Other"),
    ]

    PLATFORM_CHOICES = [
        ("LinkedIn", "LinkedIn"),
        ("Instagram", "Instagram"),
        ("TikTok", "TikTok"),
        ("YouTube", "YouTube"),
        ("Facebook", "Facebook"),
        ("X", "X"),
        ("Threads", "Threads"),
        ("Pinterest", "Pinterest"),
    ]

    target_audience = forms.MultipleChoiceField(
        choices=AUDIENCE_CHOICES,
        required=False,
        widget=forms.CheckboxSelectMultiple,
        help_text="Choose any groups that describe the people you want to reach.",
    )
    platforms = forms.MultipleChoiceField(
        choices=PLATFORM_CHOICES,
        required=False,
        widget=forms.CheckboxSelectMultiple,
        help_text="Choose the platforms you currently use or want to focus on.",
    )
    industry = forms.ChoiceField(
        required=False,
        choices=INDUSTRY_CHOICES,
        widget=forms.Select(attrs={"class": "form-select"}),
    )

    class Meta:
        model = Brand
        fields = [
            "name",
            "brand_type",
            "industry",
            "niche",
            "primary_goal",
            "target_audience",
            "platforms",
            "additional_information",
        ]
        widgets = {
            "name": forms.TextInput(attrs={
                "class": "form-control form-control-lg",
                "placeholder": "e.g. ALPHIX Studio, Glow Beauty",
                "autofocus": True,
            }),
            "brand_type": forms.Select(attrs={"class": "form-select"}),
            "niche": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "e.g. Web development for small businesses",
            }),
            "primary_goal": forms.Select(attrs={"class": "form-select"}),
            "additional_information": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 5,
                "placeholder": (
                    "Tell Workbeam about your story, products, personality, "
                    "positioning, competitors or anything else that matters."
                ),
            }),
        }
        labels = {
            "name": "Brand or project name",
            "brand_type": "What best describes this brand?",
            "industry": "Industry",
            "niche": "Niche or area of focus",
            "primary_goal": "What is your main goal?",
            "target_audience": "Who do you want to reach?",
            "platforms": "Which platforms matter to you?",
            "additional_information": "Anything else Workbeam should know?",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        if self.instance and self.instance.pk:
            self.initial.setdefault(
                "target_audience",
                [
                    item.strip()
                    for item in (self.instance.target_audience or "").split(",")
                    if item.strip()
                ],
            )
            self.initial.setdefault(
                "platforms",
                [
                    item.strip()
                    for item in (self.instance.platforms or "").split(",")
                    if item.strip()
                ],
            )

    def save(self, commit=True):
        instance = super().save(commit=False)
        instance.target_audience = ", ".join(
            self.cleaned_data.get("target_audience", [])
        )
        instance.platforms = ", ".join(
            self.cleaned_data.get("platforms", [])
        )

        if commit:
            instance.save()
        return instance


class BrandKnowledgeForm(forms.ModelForm):
    """User-editable knowledge; provenance is assigned by the server."""

    class Meta:
        model = BrandKnowledge
        fields = ["knowledge_type", "content"]
        widgets = {
            "knowledge_type": forms.Select(attrs={"class": "form-select"}),
            "content": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 5,
                "placeholder": (
                    "Write useful details in your own words. "
                    "Specific examples and clear instructions are helpful."
                ),
            }),
        }
        labels = {
            "knowledge_type": "What is this information about?",
            "content": "Information",
        }
        help_texts = {
            "knowledge_type": "Choose the section this information belongs to.",
            "content": "You can edit or remove this information later.",
        }

    def clean_content(self):
        content = self.cleaned_data["content"].strip()
        if not content:
            raise forms.ValidationError("Please enter some information.")
        return content
