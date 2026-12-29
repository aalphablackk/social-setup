import json
from copy import deepcopy
from unittest.mock import Mock, patch

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase, override_settings
from django.urls import reverse

from brands.models import Brand
from research.models import ResearchFinding, ResearchSession
from .forms import ContentBriefForm
from .models import ContentDraft
from .services.generation import (
    ContentGenerationError,
    _build_context,
    _ensure_news_evidence,
    _requires_fresh_research,
    _validate_package,
    generate_content_package,
)


User = get_user_model()


class ContentOwnershipTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="owner", password="pass12345")
        self.other = User.objects.create_user(username="other", password="pass12345")
        self.draft = ContentDraft.objects.create(
            owner=self.owner, title="Draft", topic="AI", package={"caption": "Hello"}
        )

    def test_other_user_cannot_view_draft(self):
        self.client.login(username="other", password="pass12345")
        response = self.client.get(reverse("content:detail", args=[self.draft.pk]))
        self.assertEqual(response.status_code, 404)

    def test_other_user_cannot_delete_draft(self):
        self.client.login(username="other", password="pass12345")
        response = self.client.post(reverse("content:delete", args=[self.draft.pk]))
        self.assertEqual(response.status_code, 404)
        self.assertTrue(ContentDraft.objects.filter(pk=self.draft.pk).exists())

    def test_owner_can_view_draft(self):
        self.client.login(username="owner", password="pass12345")
        self.assertEqual(self.client.get(reverse("content:detail", args=[self.draft.pk])).status_code, 200)

    def test_owner_can_open_dedicated_editor_page(self):
        self.client.login(username="owner", password="pass12345")
        response = self.client.get(reverse("content:edit", args=[self.draft.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Edit your content")

    def test_detail_page_links_to_dedicated_editor(self):
        self.client.login(username="owner", password="pass12345")
        response = self.client.get(reverse("content:detail", args=[self.draft.pk]))
        self.assertContains(response, reverse("content:edit", args=[self.draft.pk]))
        self.assertNotContains(response, 'name="slide_body_0"')

    def test_brand_must_belong_to_owner(self):
        brand = Brand.objects.create(
            name="Other brand", brand_type="personal", created_by=self.other
        )
        draft = ContentDraft(owner=self.owner, brand=brand, title="Bad", topic="Test")
        with self.assertRaises(ValidationError):
            draft.full_clean()


class ContentContextAuthorizationTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="context-owner", password="pass12345")
        self.other = User.objects.create_user(username="context-other", password="pass12345")

    def test_generation_rejects_another_users_brand(self):
        brand = Brand.objects.create(
            name="Private brand", brand_type="personal", created_by=self.other
        )
        with self.assertRaises(ContentGenerationError):
            _build_context(user=self.owner, brand=brand, finding=None)

    def test_generation_rejects_another_users_research_finding(self):
        session = ResearchSession.objects.create(
            title="Private research",
            research_brief="Private brief",
            created_by=self.other,
            status=ResearchSession.Status.COMPLETED,
        )
        finding = ResearchFinding.objects.create(
            session=session,
            finding_type=ResearchFinding.FindingType.TOPIC,
            finding="Private finding",
        )
        with self.assertRaises(ContentGenerationError):
            _build_context(user=self.owner, brand=None, finding=finding)

    def test_generation_rejects_incomplete_research_session(self):
        session = ResearchSession.objects.create(
            title="Incomplete research",
            research_brief="Brief",
            created_by=self.owner,
            status=ResearchSession.Status.DRAFT,
        )
        finding = ResearchFinding.objects.create(
            session=session,
            finding_type=ResearchFinding.FindingType.TOPIC,
            finding="Unfinished finding",
        )
        with self.assertRaises(ContentGenerationError):
            _build_context(user=self.owner, brand=None, finding=finding)




class ContentBriefFormResearchScopeTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="research-form-user", password="pass12345")
        self.brand_one = Brand.objects.create(
            name="Brand One", brand_type="business", created_by=self.user
        )
        self.brand_two = Brand.objects.create(
            name="Brand Two", brand_type="creator", created_by=self.user
        )
        self.session_one = ResearchSession.objects.create(
            brand=self.brand_one, title="Brand One research", research_brief="Brief",
            created_by=self.user, status=ResearchSession.Status.COMPLETED,
        )
        self.session_two = ResearchSession.objects.create(
            brand=self.brand_two, title="Brand Two research", research_brief="Brief",
            created_by=self.user, status=ResearchSession.Status.COMPLETED,
        )
        self.independent_session = ResearchSession.objects.create(
            title="Independent research", research_brief="Brief",
            created_by=self.user, status=ResearchSession.Status.COMPLETED,
        )
        self.finding_one = ResearchFinding.objects.create(
            session=self.session_one, finding_type=ResearchFinding.FindingType.TOPIC,
            topic="Brand One insight", finding="Evidence one",
        )
        self.finding_two = ResearchFinding.objects.create(
            session=self.session_two, finding_type=ResearchFinding.FindingType.TOPIC,
            topic="Brand Two insight", finding="Evidence two",
        )
        self.independent_finding = ResearchFinding.objects.create(
            session=self.independent_session, finding_type=ResearchFinding.FindingType.TOPIC,
            topic="Independent insight", finding="Evidence independent",
        )

    def test_unfiltered_research_options_are_grouped_by_brand(self):
        form = ContentBriefForm(user=self.user)
        groups = [label for label, options in form.fields["research_finding"].choices if isinstance(options, (list, tuple))]
        self.assertIn("Brand One", groups)
        self.assertIn("Brand Two", groups)
        self.assertIn("Independent research", groups)

    def test_selected_brand_limits_research_queryset_to_that_brand(self):
        form = ContentBriefForm(data={"brand": str(self.brand_one.pk)}, user=self.user)
        self.assertEqual(
            list(form.fields["research_finding"].queryset),
            [self.finding_one],
        )


    def test_prefilled_brand_keeps_other_owned_options_for_switching(self):
        form = ContentBriefForm(initial={"brand": str(self.brand_one.pk)}, user=self.user)
        self.assertCountEqual(
            list(form.fields["research_finding"].queryset),
            [self.finding_one, self.finding_two, self.independent_finding],
        )

    def test_invalid_brand_does_not_crash_form_construction(self):
        form = ContentBriefForm(data={"brand": "not-an-id"}, user=self.user)
        self.assertEqual(list(form.fields["research_finding"].queryset), [])
        self.assertFalse(form.is_valid())
        self.assertIn("brand", form.errors)

    def test_guided_fields_still_accept_custom_values(self):
        form = ContentBriefForm(user=self.user)
        self.assertEqual(form.fields["direction"].clean("Education"), "Education")
        self.assertEqual(form.fields["tone"].clean("Practical"), "Practical")
        self.assertEqual(form.fields["audience"].clean("Small business owners"), "Small business owners")
        self.assertEqual(
            form.fields["recognition_goal"].clean("Useful AI educator"),
            "Useful AI educator",
        )


class ContentOutputValidationTests(TestCase):
    def valid_payload(self):
        return {
            "ideas": [{
                "title": "A better AI workflow", "angle": "Hidden cost",
                "audience_tension": "Time pressure", "why_it_stands_out": "Specific",
                "brand_fit": "Relevant",
            }],
            "package": {
                "strategy": {
                    "audience_stage": "problem_aware",
                    "primary_engagement_action": "comment",
                    "conversation_prompt": "What part of this workflow takes you the most time?",
                    "monetization_fit": "none",
                    "conversion_destination": "none",
                    "conversion_note": "Build trust through a useful discussion.",
                    "offer_reference": "",
                    "success_metric": "meaningful_replies",
                },
                "hook": "A clear hook", "caption": "Context", "cta": "Share your view",
                "explanation": "It helps", "presentation": "Use a simple visual",
                "carousel": [
                    {"number": 1, "heading": "Start", "body": "Context"},
                    {"number": 2, "heading": "Problem", "body": "Why"},
                    {"number": 3, "heading": "Action", "body": "How"},
                ],
                "talking_head": {
                    "spoken_hook": "Start here", "script": "A short script",
                    "closing": "Your turn", "delivery_notes": "Speak naturally",
                    "beats": ["Explain the problem"], "on_screen_text": ["One useful idea"],
                },
            },
        }

    def test_valid_package_is_normalized(self):
        clean = _validate_package(self.valid_payload(), "both")
        self.assertEqual(len(clean["package"]["carousel"]), 3)
        self.assertEqual(clean["ideas"][0]["title"], "A better AI workflow")
        self.assertEqual(clean["package"]["carousel"][0]["heading"], clean["package"]["hook"])
        self.assertEqual(clean["package"]["carousel"][1]["heading"], "Problem")

    def test_strategy_contract_preserves_engagement_without_forcing_sales(self):
        strategy = _validate_package(self.valid_payload(), "both")["package"]["strategy"]
        self.assertEqual(strategy["primary_engagement_action"], "comment")
        self.assertEqual(strategy["monetization_fit"], "none")
        self.assertEqual(strategy["conversion_destination"], "none")
        self.assertIn("workflow", strategy["conversation_prompt"])

    def test_unsupported_strategy_enum_is_rejected(self):
        payload = self.valid_payload()
        payload["package"]["strategy"]["monetization_fit"] = "guaranteed_revenue"
        with self.assertRaisesRegex(ContentGenerationError, "strategy field"):
            _validate_package(payload, "both")

    def test_strategy_prompt_prohibits_fabricated_offers_and_empty_engagement_bait(self):
        provider = Mock()
        provider.generate_text.return_value = json.dumps(self.valid_payload())
        with patch("content.services.generation.get_ai_provider", return_value=provider):
            user = User.objects.create_user(username="strategy-prompt-user", password="pass12345")
            generate_content_package(
                user=user,
                brief={"topic": "Better client onboarding", "objective": "engagement",
                       "platform": "linkedin", "content_format": "both"},
            )
        prompt = provider.generate_text.call_args.args[0]
        self.assertIn("ENGAGEMENT AND MONETIZATION STRATEGY", prompt)
        self.assertIn("Never invent prices, discounts, affiliate links", prompt)
        self.assertIn("comment YES", prompt)

    def test_double_hyphen_separators_are_removed_from_generated_text(self):
        payload = self.valid_payload()
        payload["package"]["hook"] = "Stop wasting time -- start with one clear step"
        payload["package"]["carousel"][0]["body"] = "First point -- second point"
        clean = _validate_package(payload, "both")
        self.assertNotIn("--", clean["package"]["hook"])
        self.assertNotIn("--", clean["package"]["carousel"][0]["body"])
        self.assertEqual(clean["package"]["hook"], "Stop wasting time. start with one clear step")
        self.assertEqual(clean["package"]["carousel"][0]["heading"], clean["package"]["hook"])

    @patch("content.services.generation.get_ai_provider")
    def test_generation_uses_requested_provider_and_pinned_model(self, get_provider):
        provider = Mock()
        provider.generate_text.return_value = json.dumps(self.valid_payload())
        get_provider.return_value = provider
        user = User.objects.create_user(username="provider-generation", password="pass12345")
        brief = {
            "topic": "A practical AI workflow",
            "brief": "Explain the trade-offs.",
            "objective": "education",
            "platform": "linkedin",
            "content_format": "both",
            "tone": "practical",
            "audience": "small business owners",
            "recognition_goal": "clear educator",
        }

        result = generate_content_package(
            user=user,
            brief=brief,
            provider_name="openai",
            model_name="test-openai-model",
            operation="caption",
        )

        self.assertEqual(result["ideas"][0]["title"], "A better AI workflow")
        get_provider.assert_called_once_with(
            provider_name="openai",
            user=user,
            operation="caption",
        )
        provider.generate_text.assert_called_once()
        prompt = provider.generate_text.call_args.args[0]
        self.assertIn("simple, everyday English", prompt)
        self.assertIn("CAPTION HUMAN-PERSPECTIVE RULE", prompt)
        self.assertIn("PLATFORM-NATIVE COPY", prompt)
        self.assertIn("often 5–18 words per slide", prompt)
        self.assertIn("Never turn an unsupported generalization into a percentage", prompt)
        self.assertIn("General hypothetical examples are allowed if clearly hypothetical", prompt)
        self.assertIn("Never instruct an image model to draw text", prompt)
        self.assertIn("HUMAN-ANGLE EDITORIAL FRAMEWORK", prompt)
        self.assertIn("RELATABILITY WITHOUT FABRICATION", prompt)
        self.assertIn("EDITORIAL SELF-REVIEW", prompt)
        self.assertIn("could be mistaken for a real personal experience", prompt)
        self.assertIn("Never invent first-person experience", prompt)
        self.assertIn("HASHTAG RULE", prompt)
        self.assertIn('"platform_validated": no live platform hashtag validation is available', prompt)
        self.assertIn("slide 1 MUST be the hook slide", prompt)
        self.assertIn("exact same text as package.hook", prompt)
        self.assertIn("Do not begin with a greeting, definition, background, agenda or generic introduction", prompt)
        self.assertEqual(
            provider.generate_text.call_args.kwargs["model"],
            "test-openai-model",
        )
        self.assertEqual(
            provider.generate_text.call_args.kwargs["task_type"],
            "caption",
        )

    def test_structured_hashtag_groups_are_normalized_and_labeled_as_suggestions(self):
        payload = self.valid_payload()
        payload["package"]["hashtags"] = [
            {
                "category": "niche_topic",
                "tags": ["#ArtificialIntelligence", "small_business"],
                "provenance": "ai_suggested",
            },
            {
                "category": "audience_community",
                "tags": ["#Founders"],
                "provenance": "ai_suggested",
            },
        ]
        clean = _validate_package(payload, "both")
        self.assertEqual(
            clean["package"]["hashtags"][0]["tags"],
            ["#ArtificialIntelligence", "#small_business"],
        )
        self.assertEqual(
            clean["package"]["hashtags"][0]["provenance"],
            "ai_suggested",
        )

    def test_research_supported_hashtags_require_and_accept_research_context(self):
        payload = self.valid_payload()
        payload["package"]["hashtags"] = [{
            "category": "niche_topic",
            "tags": ["#AIResearch"],
            "provenance": "research_supported",
        }]

        with self.assertRaisesRegex(ContentGenerationError, "Hashtag provenance is invalid"):
            _validate_package(payload, "both")

        clean = _validate_package(
            payload,
            "both",
            has_research_context=True,
        )
        self.assertEqual(
            clean["package"]["hashtags"][0]["provenance"],
            "research_supported",
        )

    def test_ai_suggested_hashtags_remain_valid_without_research_context(self):
        payload = self.valid_payload()
        payload["package"]["hashtags"] = [{
            "category": "niche_topic",
            "tags": ["#ContentStrategy"],
            "provenance": "ai_suggested",
        }]

        clean = _validate_package(payload, "both", has_research_context=False)

        self.assertEqual(
            clean["package"]["hashtags"][0]["provenance"],
            "ai_suggested",
        )

    def test_hashtag_output_cannot_claim_platform_validation(self):
        payload = self.valid_payload()
        payload["package"]["hashtags"] = [{
            "category": "niche_topic",
            "tags": ["#AI"],
            "provenance": "platform_validated",
        }]
        with self.assertRaises(ContentGenerationError):
            _validate_package(payload, "both")

    def test_invalid_hashtag_characters_are_rejected(self):
        payload = self.valid_payload()
        payload["package"]["hashtags"] = [{
            "category": "niche_topic",
            "tags": ["#AI!"],
            "provenance": "ai_suggested",
        }]
        with self.assertRaises(ContentGenerationError):
            _validate_package(payload, "both")

    def test_missing_carousel_is_rejected(self):
        payload = self.valid_payload()
        payload["package"]["carousel"] = []
        with self.assertRaises(ContentGenerationError):
            _validate_package(payload, "both")

    def test_malformed_talking_head_cue_list_is_rejected(self):
        payload = self.valid_payload()
        payload["package"]["talking_head"]["beats"] = "not-a-list"
        with self.assertRaises(ContentGenerationError):
            _validate_package(payload, "both")

    def test_malformed_idea_is_not_saved_as_success(self):
        payload = self.valid_payload()
        payload["ideas"] = [{"title": "", "angle": "", "audience_tension": "", "why_it_stands_out": ""}]
        with self.assertRaises(ContentGenerationError):
            _validate_package(payload, "both")


class CurrentNewsEvidenceTests(TestCase):
    def test_news_direction_requires_fresh_research(self):
        self.assertTrue(_requires_fresh_research({"topic": "AI", "direction": "latest AI news"}))

    def test_evergreen_topic_does_not_require_news_research(self):
        self.assertFalse(_requires_fresh_research({"topic": "How to learn Python", "direction": "education"}))


class CurrentNewsEvidenceGuardTests(TestCase):
    def test_news_content_without_research_is_blocked(self):
        with self.assertRaises(ContentGenerationError):
            _ensure_news_evidence({"topic": "AI news", "direction": ""}, None)


@override_settings(GEMINI_API_KEY="test-key", GEMINI_MODEL="test-gemini-model")
class AngleSelectionViewTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="creator", password="pass12345")
        self.ideas = [
            {
                "title": "Angle one", "angle": "A first perspective",
                "audience_tension": "Audience problem", "why_it_stands_out": "Distinct",
                "brand_fit": "Good fit",
            },
            {
                "title": "Angle two", "angle": "A different perspective",
                "audience_tension": "Another problem", "why_it_stands_out": "More distinctive",
                "brand_fit": "Good fit",
            },
        ]
        self.draft = ContentDraft.objects.create(
            owner=self.user, title="Angle one", topic="AI",
            selected_angle=self.ideas[0], package={"ideas": self.ideas},
        )


    @patch("content.views.generate_content_package")
    def test_selecting_another_angle_from_approved_content_creates_a_new_draft(self, generate):
        self.draft.status = ContentDraft.Status.APPROVED
        self.draft.package = {"ideas": self.ideas, "hook": "Approved hook", "caption": "Approved caption"}
        self.draft.save()
        generate.return_value = {
            "ideas": self.ideas,
            "package": {
                "hook": "New draft hook", "carousel": [], "caption": "New draft caption",
                "cta": "Comment", "explanation": "Reason", "presentation": "Present clearly",
                "talking_head": None, "claim_notes": "",
            },
        }
        self.client.login(username="creator", password="pass12345")
        response = self.client.post(
            reverse("content:select_angle", args=[self.draft.pk]),
            {"angle_index": "1"},
        )
        new_draft = ContentDraft.objects.exclude(pk=self.draft.pk).get(owner=self.user)
        self.assertRedirects(response, reverse("content:detail", args=[new_draft.pk]))
        self.draft.refresh_from_db()
        self.assertEqual(self.draft.status, ContentDraft.Status.APPROVED)
        self.assertEqual(self.draft.selected_angle["title"], "Angle one")
        self.assertEqual(self.draft.package["hook"], "Approved hook")
        self.assertEqual(new_draft.status, ContentDraft.Status.DRAFT)
        self.assertEqual(new_draft.selected_angle["title"], "Angle two")
        self.assertEqual(new_draft.package["hook"], "New draft hook")

    @patch("content.views.generate_content_package")
    def test_selecting_an_angle_rebuilds_the_package_around_it(self, generate):
        generate.return_value = {
            "ideas": self.ideas,
            "package": {
                "hook": "New hook", "carousel": [], "caption": "New caption",
                "cta": "Comment", "explanation": "Reason", "presentation": "Present clearly",
                "talking_head": None, "claim_notes": "",
            },
        }
        self.client.login(username="creator", password="pass12345")
        response = self.client.post(
            reverse("content:select_angle", args=[self.draft.pk]),
            {"angle_index": "1"},
        )
        self.assertRedirects(response, reverse("content:detail", args=[self.draft.pk]))
        self.draft.refresh_from_db()
        self.assertEqual(self.draft.selected_angle["title"], "Angle two")
        self.assertEqual(self.draft.title, "Angle two")
        self.assertEqual(self.draft.package["hook"], "New hook")
        self.assertEqual(self.draft.ai_provider, "gemini")
        self.assertEqual(self.draft.ai_model, "test-gemini-model")


class ContentFieldEditingTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="editor", password="pass12345")
        self.draft = ContentDraft.objects.create(
            owner=self.user, title="Old title", topic="AI",
            package={
                "hook": "Old hook", "caption": "Old caption", "cta": "Old CTA",
                "explanation": "Old explanation", "presentation": "Old presentation",
                "claim_notes": "", "carousel": [
                    {"number": 1, "heading": "Old heading", "body": "Old body", "visual_direction": "Old visual"}
                ],
                "talking_head": {
                    "spoken_hook": "Old spoken hook", "script": "Old script",
                    "closing": "Old closing", "delivery_notes": "Old notes",
                    "beats": [], "on_screen_text": [],
                },
            },
        )

    def test_editing_approved_content_creates_a_new_draft_snapshot(self):
        original_package = deepcopy(self.draft.package)
        self.draft.status = ContentDraft.Status.APPROVED
        self.draft.save(update_fields=["status"])
        self.client.login(username="editor", password="pass12345")
        response = self.client.post(reverse("content:update", args=[self.draft.pk]), {
            "title": "Edited working copy", "hook": "New hook", "caption": "New caption",
            "cta": "New CTA", "explanation": "New explanation",
            "presentation": "New presentation", "claim_notes": "Checked",
            "slide_heading_0": "New heading", "slide_body_0": "New body",
            "slide_visual_0": "New visual", "script_spoken_hook": "New spoken hook",
            "script_body": "New script", "script_closing": "New closing",
            "script_delivery_notes": "New notes",
            "script_beats": "Explain the point",
            "script_on_screen_text": "One clear headline",
        })
        new_draft = ContentDraft.objects.exclude(pk=self.draft.pk).get(owner=self.user)
        self.assertRedirects(response, reverse("content:detail", args=[new_draft.pk]))
        self.draft.refresh_from_db()
        self.assertEqual(self.draft.status, ContentDraft.Status.APPROVED)
        self.assertEqual(self.draft.package, original_package)
        self.assertEqual(new_draft.status, ContentDraft.Status.DRAFT)
        self.assertEqual(new_draft.title, "Edited working copy")
        self.assertEqual(new_draft.package["caption"], "New caption")

    def test_owner_can_edit_structured_hashtag_groups(self):
        self.draft.package["hashtags"] = [{
            "category": "niche_topic",
            "tags": ["#OldTag"],
            "provenance": "ai_suggested",
        }]
        self.draft.save(update_fields=["package"])
        self.client.login(username="editor", password="pass12345")
        response = self.client.post(reverse("content:update", args=[self.draft.pk]), {
            "title": "Updated title", "hook": "New hook", "caption": "New caption",
            "cta": "New CTA", "explanation": "New explanation",
            "presentation": "New presentation", "claim_notes": "Checked",
            "hashtags_niche_topic": "#NewTag, #SecondTag",
            "slide_heading_0": "New heading", "slide_body_0": "New body",
            "slide_visual_0": "New visual", "script_spoken_hook": "New spoken hook",
            "script_body": "New script", "script_closing": "New closing",
            "script_delivery_notes": "New notes",
            "script_beats": "Explain the point",
            "script_on_screen_text": "One clear headline",
        })
        self.assertRedirects(response, reverse("content:detail", args=[self.draft.pk]))
        self.draft.refresh_from_db()
        self.assertEqual(
            self.draft.package["hashtags"][0]["tags"],
            ["#NewTag", "#SecondTag"],
        )
        self.assertEqual(self.draft.package["hashtags"][0]["provenance"], "user_edited")

    def test_owner_can_edit_assets_without_json_manipulation(self):
        self.client.login(username="editor", password="pass12345")
        response = self.client.post(reverse("content:update", args=[self.draft.pk]), {
            "title": "Updated title", "hook": "New hook", "caption": "New caption",
            "cta": "New CTA", "explanation": "New explanation",
            "presentation": "New presentation", "claim_notes": "Checked",
            "slide_heading_0": "New heading", "slide_body_0": "New body",
            "slide_visual_0": "New visual", "script_spoken_hook": "New spoken hook",
            "script_body": "New script", "script_closing": "New closing",
            "script_delivery_notes": "New notes",
            "script_beats": "Open with a question\nExplain the trade-off",
            "script_on_screen_text": "One clear headline\nThree practical steps",
        })
        self.assertRedirects(response, reverse("content:detail", args=[self.draft.pk]))
        self.draft.refresh_from_db()
        self.assertEqual(self.draft.package["carousel"][0]["body"], "New body")
        self.assertEqual(self.draft.package["talking_head"]["script"], "New script")
        self.assertEqual(
            self.draft.package["talking_head"]["beats"],
            ["Open with a question", "Explain the trade-off"],
        )
        self.assertEqual(
            self.draft.package["talking_head"]["on_screen_text"],
            ["One clear headline", "Three practical steps"],
        )
        self.assertEqual(self.draft.package["caption"], "New caption")


class ContentStudioExperienceTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="studio-user", password="pass12345")
        self.draft = ContentDraft.objects.create(
            owner=self.user, title="A useful content idea", topic="Building with AI",
            package={
                "hook": "Start with the real problem",
                "caption": "A thoughtful caption",
                "cta": "Share your experience",
                "explanation": "It is useful because it is specific.",
                "presentation": "Use a simple visual.",
                "claim_notes": "",
                "hashtags": [{
                    "category": "niche_topic",
                    "tags": ["#ContentStrategy", "#CreatorEducation"],
                    "provenance": "ai_suggested",
                }],
                "carousel": [
                    {"number": 1, "heading": "Start with the real problem", "body": "A useful opening slide.", "visual_direction": "Bold headline with generous negative space."},
                    {"number": 2, "heading": "Show the practical shift", "body": "A clear second step.", "visual_direction": "Simple two-column comparison."},
                ],
                "ideas": [],
                "talking_head": None,
            },
        )
        self.client.login(username="studio-user", password="pass12345")

    def test_creation_page_uses_workbeam_content_layout_and_generation_feedback(self):
        response = self.client.get(reverse("content:create"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Workbeam Content Engine")
        self.assertContains(response, "Your starting point")
        self.assertContains(response, "Connect your context")
        self.assertContains(response, "Shape the outcome")
        self.assertContains(response, "Choose your AI provider")
        self.assertContains(response, "Generate with")
        self.assertContains(response, "Conversational and natural")
        self.assertContains(response, "Current industry or news")
        self.assertContains(response, "Small business owners")
        self.assertContains(response, "A distinctive creative perspective")
        self.assertContains(response, "Describe your tone")
        self.assertContains(response, "btn-outline-secondary mt-3")
        self.assertContains(response, 'name="provider"')
        rendered = response.content.decode()
        self.assertLess(
            rendered.index('<form method="post" data-loading-overlay="true"'),
            rendered.index('id="id_provider"'),
        )
        self.assertContains(response, 'data-loading-overlay="true"')
        self.assertContains(response, "Developing your content")
        self.assertContains(response, 'name="provider"')
        self.assertContains(response, "Configure Gemini / OpenAI")
        self.assertContains(response, 'data-choice-cards="cards"')
        self.assertContains(response, 'data-choice-cards="chips"')
        self.assertContains(response, "enhanceChoiceCards")
        self.assertContains(response, "Live creative brief")
        self.assertContains(response, 'data-brief-summary="topic"')
        self.assertContains(response, 'data-brief-summary="research"')
        self.assertContains(response, 'data-brief-summary="objective"')
        self.assertContains(response, 'data-brief-summary="recognition"')
        self.assertContains(response, "updateBriefPreview")

    def test_draft_detail_exposes_loading_feedback_for_regeneration_and_saving(self):
        response = self.client.get(reverse("content:detail", args=[self.draft.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'data-loading-overlay="true"')
        self.assertContains(response, "Regenerating your package")
        self.assertContains(response, 'name="provider"')
        self.assertContains(response, "AI providers")
        self.assertContains(response, 'aria-label="AI provider for full package"')
        self.assertContains(response, 'aria-label="AI provider for caption"')
        editor_response = self.client.get(reverse("content:edit", args=[self.draft.pk]))
        self.assertEqual(editor_response.status_code, 200)
        self.assertContains(editor_response, 'data-loading-text="Saving changes..."')
        self.assertContains(response, 'data-carousel-studio')
        self.assertContains(response, 'data-carousel-next')
        self.assertContains(response, 'data-carousel-prev')
        self.assertContains(response, 'data-carousel-jump="1"')
        self.assertContains(response, "Bold headline with generous negative space.")
        self.assertContains(response, "Show the practical shift")
        self.assertContains(response, "Simple two-column comparison.")
        self.assertContains(response, "Your carousel")
        self.assertContains(response, "Hashtag suggestions")
        self.assertContains(response, "Regenerate hashtags")
        self.assertContains(response, 'aria-label="AI provider for hashtags"')


class ContentLibraryViewTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="library-owner", password="pass12345")
        self.other = User.objects.create_user(username="library-other", password="pass12345")
        self.draft = ContentDraft.objects.create(
            owner=self.owner, title="Draft: AI basics", topic="Beginner education"
        )
        self.approved = ContentDraft.objects.create(
            owner=self.owner, title="Approved: Better workflows", topic="Small business",
            status=ContentDraft.Status.APPROVED,
        )
        self.archived = ContentDraft.objects.create(
            owner=self.owner, title="Archived: Old campaign", topic="Campaign",
            status=ContentDraft.Status.ARCHIVED,
        )
        ContentDraft.objects.create(
            owner=self.other, title="Private approved content", topic="Private",
            status=ContentDraft.Status.APPROVED,
        )
        self.client.login(username="library-owner", password="pass12345")

    def test_library_shows_approved_content_filter_and_counts(self):
        response = self.client.get(reverse("content:home"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Approved")
        self.assertEqual(response.context["status_counts"]["all"], 3)
        self.assertEqual(response.context["status_counts"]["approved"], 1)

    def test_approved_filter_lists_only_current_users_approved_content(self):
        response = self.client.get(reverse("content:home"), {"status": "approved"})
        self.assertEqual(response.status_code, 200)
        self.assertQuerySetEqual(
            response.context["drafts"],
            [self.approved],
        )
        self.assertContains(response, "Approved: Better workflows")
        self.assertNotContains(response, "Private approved content")

    def test_draft_and_archived_filters_are_separate(self):
        draft_response = self.client.get(reverse("content:home"), {"status": "draft"})
        archived_response = self.client.get(reverse("content:home"), {"status": "archived"})
        self.assertQuerySetEqual(draft_response.context["drafts"], [self.draft])
        self.assertQuerySetEqual(archived_response.context["drafts"], [self.archived])

    def test_library_search_matches_title_or_topic_within_owner_scope(self):
        response = self.client.get(reverse("content:home"), {"q": "small business"})
        self.assertEqual(response.status_code, 200)
        self.assertQuerySetEqual(response.context["drafts"], [self.approved])
        self.assertNotContains(response, "Private approved content")

    def test_unknown_status_falls_back_to_all(self):
        response = self.client.get(reverse("content:home"), {"status": "unknown"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["active_status"], "all")
        self.assertEqual(response.context["result_count"], 3)

    def test_owner_can_move_approved_content_back_to_drafts(self):
        response = self.client.post(
            reverse("content:status", args=[self.approved.pk, ContentDraft.Status.DRAFT])
        )
        self.assertRedirects(response, reverse("content:detail", args=[self.approved.pk]))
        self.approved.refresh_from_db()
        self.assertEqual(self.approved.status, ContentDraft.Status.DRAFT)

    def test_approved_content_detail_shows_approved_state_and_return_action(self):
        response = self.client.get(reverse("content:detail", args=[self.approved.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Approved")
        self.assertContains(response, "Move to drafts")


class EngagementMonetizationEditorTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="strategy-editor", password="pass12345",
        )
        self.draft = ContentDraft.objects.create(
            owner=self.user,
            title="A useful post",
            topic="Client onboarding",
            package={
                "hook": "A clear hook",
                "caption": "A helpful caption",
                "cta": "Tell me your approach",
                "explanation": "The post teaches a useful lesson.",
                "presentation": "Use a clear visual.",
                "claim_notes": "",
                "carousel": [],
                "strategy": {
                    "audience_stage": "problem_aware",
                    "primary_engagement_action": "comment",
                    "conversation_prompt": "Which step slows your onboarding down?",
                    "monetization_fit": "none",
                    "conversion_destination": "none",
                    "conversion_note": "Build trust through discussion.",
                    "offer_reference": "",
                    "success_metric": "meaningful_replies",
                },
            },
        )
        self.client.login(username="strategy-editor", password="pass12345")

    def test_detail_and_editor_show_strategy_fields(self):
        detail = self.client.get(reverse("content:detail", args=[self.draft.pk]))
        self.assertEqual(detail.status_code, 200)
        self.assertContains(detail, "Engagement &amp; growth plan")
        self.assertContains(detail, "Which step slows your onboarding down?")
        editor = self.client.get(reverse("content:edit", args=[self.draft.pk]))
        self.assertEqual(editor.status_code, 200)
        self.assertContains(editor, 'name="strategy_monetization_fit"')
        self.assertContains(editor, 'name="strategy_conversation_prompt"')

    def test_strategy_edits_are_validated_and_persisted(self):
        response = self.client.post(
            reverse("content:update", args=[self.draft.pk]),
            {
                "title": self.draft.title,
                "hook": "A clear hook",
                "caption": "A helpful caption",
                "cta": "Tell me your approach",
                "explanation": "The post teaches a useful lesson.",
                "presentation": "Use a clear visual.",
                "claim_notes": "",
                "strategy_audience_stage": "solution_aware",
                "strategy_primary_engagement_action": "save",
                "strategy_conversation_prompt": "What would you save and revisit?",
                "strategy_monetization_fit": "none",
                "strategy_conversion_destination": "none",
                "strategy_conversion_note": "No direct conversion is intended.",
                "strategy_offer_reference": "",
                "strategy_success_metric": "saves",
            },
        )
        self.assertEqual(response.status_code, 302)
        self.draft.refresh_from_db()
        strategy = self.draft.package["strategy"]
        self.assertEqual(strategy["audience_stage"], "solution_aware")
        self.assertEqual(strategy["primary_engagement_action"], "save")
        self.assertEqual(strategy["success_metric"], "saves")

    def test_unsupported_strategy_value_is_rejected(self):
        response = self.client.post(
            reverse("content:update", args=[self.draft.pk]),
            {
                "title": self.draft.title,
                "strategy_audience_stage": "invented_stage",
            },
        )
        self.assertEqual(response.status_code, 302)
        self.draft.refresh_from_db()
        self.assertEqual(self.draft.package["strategy"]["audience_stage"], "problem_aware")
