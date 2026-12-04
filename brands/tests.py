from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse

from brands.forms import BrandForm, BrandKnowledgeForm
from brands.models import Brand, BrandKnowledge


User = get_user_model()


@override_settings(
    LOGIN_URL="/accounts/login/",
    PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"],
)
class BrandBrainTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="brand_tester",
            password="test-password",
        )
        self.other_user = User.objects.create_user(
            username="other_tester",
            password="test-password",
        )
        self.brand = Brand.objects.create(
            name="Test Brand",
            brand_type=Brand.BrandType.BUSINESS,
            industry="technology",
            niche="Business automation",
            primary_goal=Brand.Goal.GET_CLIENTS,
            created_by=self.user,
        )
        self.client.force_login(self.user)

    def create_knowledge(self, **kwargs):
        defaults = {
            "brand": self.brand,
            "knowledge_type": BrandKnowledge.KnowledgeType.STORY,
            "content": "A useful brand detail.",
            "source": BrandKnowledge.Source.USER,
        }
        defaults.update(kwargs)
        return BrandKnowledge.objects.create(**defaults)

    def test_brand_creation_and_defaults(self):
        brand = Brand.objects.create(
            name="Second Brand",
            brand_type=Brand.BrandType.CREATOR,
            created_by=self.user,
        )
        self.assertTrue(brand.is_active)
        self.assertEqual(brand.target_audience, "")
        self.assertEqual(brand.platforms, "")

    def test_brand_list_requires_login(self):
        self.client.logout()
        response = self.client.get(reverse("brands:list"))
        self.assertEqual(response.status_code, 302)

    def test_brand_list_shows_only_users_active_brands(self):
        Brand.objects.create(
            name="Other User Brand",
            brand_type=Brand.BrandType.PERSONAL,
            created_by=self.other_user,
        )
        inactive = Brand.objects.create(
            name="Inactive Brand",
            brand_type=Brand.BrandType.BUSINESS,
            created_by=self.user,
            is_active=False,
        )
        response = self.client.get(reverse("brands:list"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.brand.name)
        self.assertNotContains(response, "Other User Brand")
        self.assertNotContains(response, inactive.name)

    def test_industry_code_has_a_readable_display_label(self):
        self.brand.industry = "technology"
        self.brand.save(update_fields=["industry"])

        self.assertEqual(self.brand.industry_display, "Technology")

    def test_brand_create_assigns_authenticated_owner(self):
        response = self.client.post(
            reverse("brands:create"),
            {
                "name": "New Studio",
                "brand_type": Brand.BrandType.AGENCY,
                "industry": "technology",
                "niche": "",
                "primary_goal": "",
                "target_audience": [],
                "platforms": [],
                "additional_information": "",
            },
        )
        self.assertEqual(response.status_code, 302)
        created = Brand.objects.get(name="New Studio")
        self.assertEqual(created.created_by, self.user)

    def test_brand_detail_is_private_to_owner(self):
        response = self.client.get(reverse("brands:detail", args=[self.brand.pk]))
        self.assertEqual(response.status_code, 200)
        self.client.force_login(self.other_user)
        response = self.client.get(reverse("brands:detail", args=[self.brand.pk]))
        self.assertEqual(response.status_code, 404)

    def test_brand_update_changes_existing_brand(self):
        response = self.client.post(
            reverse("brands:update", args=[self.brand.pk]),
            {
                "name": "Updated Test Brand",
                "brand_type": Brand.BrandType.BUSINESS,
                "industry": "technology",
                "niche": "AI tools",
                "primary_goal": Brand.Goal.GET_CLIENTS,
                "target_audience": ["Businesses", "Entrepreneurs"],
                "platforms": ["LinkedIn"],
                "additional_information": "Updated details",
            },
        )
        self.assertEqual(response.status_code, 302)
        self.brand.refresh_from_db()
        self.assertEqual(self.brand.name, "Updated Test Brand")
        self.assertEqual(self.brand.niche, "AI tools")
        self.assertEqual(self.brand.target_audience, "Businesses, Entrepreneurs")
        self.assertEqual(self.brand.platforms, "LinkedIn")

    def test_brand_form_restores_multiple_choice_values_on_edit(self):
        self.brand.target_audience = "Businesses, Entrepreneurs"
        self.brand.platforms = "LinkedIn, Instagram"
        self.brand.save()
        form = BrandForm(instance=self.brand)
        self.assertEqual(
            form["target_audience"].value(),
            ["Businesses", "Entrepreneurs"],
        )
        self.assertEqual(
            form["platforms"].value(),
            ["LinkedIn", "Instagram"],
        )

    def test_brand_knowledge_page_shows_only_active_items(self):
        active = self.create_knowledge()
        removed = self.create_knowledge(content="Archived context")
        removed.is_active = False
        removed.save()
        response = self.client.get(reverse("brands:knowledge", args=[self.brand.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, active.content)
        self.assertNotContains(response, removed.content)

    def test_brand_knowledge_can_be_saved(self):
        response = self.client.post(
            reverse("brands:knowledge_save", args=[self.brand.pk]),
            {
                "knowledge_type": BrandKnowledge.KnowledgeType.VOICE,
                "content": "Clear, helpful, and practical.",
                "source": BrandKnowledge.Source.AI,
            },
        )
        self.assertEqual(response.status_code, 302)
        item = BrandKnowledge.objects.get(brand=self.brand)
        self.assertEqual(item.knowledge_type, BrandKnowledge.KnowledgeType.VOICE)
        self.assertEqual(item.content, "Clear, helpful, and practical.")
        # A user cannot spoof the provenance/source field through form data.
        self.assertEqual(item.source, BrandKnowledge.Source.USER)

    def test_knowledge_save_rejects_blank_content(self):
        response = self.client.post(
            reverse("brands:knowledge_save", args=[self.brand.pk]),
            {
                "knowledge_type": BrandKnowledge.KnowledgeType.STORY,
                "content": "   ",
            },
        )
        self.assertEqual(response.status_code, 400)
        self.assertFalse(BrandKnowledge.objects.filter(brand=self.brand).exists())

    def test_knowledge_save_requires_post(self):
        response = self.client.get(
            reverse("brands:knowledge_save", args=[self.brand.pk])
        )
        self.assertEqual(response.status_code, 405)

    def test_knowledge_can_be_updated(self):
        item = self.create_knowledge()
        response = self.client.post(
            reverse("brands:knowledge_update", args=[self.brand.pk, item.pk]),
            {
                "knowledge_type": BrandKnowledge.KnowledgeType.VOICE,
                "content": "Warm, clear and confident.",
            },
        )
        self.assertEqual(response.status_code, 302)
        item.refresh_from_db()
        self.assertEqual(item.knowledge_type, BrandKnowledge.KnowledgeType.VOICE)
        self.assertEqual(item.content, "Warm, clear and confident.")

    def test_knowledge_update_page_is_available(self):
        item = self.create_knowledge()
        response = self.client.get(
            reverse("brands:knowledge_update", args=[self.brand.pk, item.pk])
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Edit brand information")

    def test_knowledge_can_be_removed_without_hard_deleting_history(self):
        item = self.create_knowledge()
        response = self.client.post(
            reverse("brands:knowledge_delete", args=[self.brand.pk, item.pk])
        )
        self.assertEqual(response.status_code, 302)
        item.refresh_from_db()
        self.assertFalse(item.is_active)
        self.assertTrue(BrandKnowledge.objects.filter(pk=item.pk).exists())

    def test_cannot_add_knowledge_to_another_users_brand(self):
        self.client.force_login(self.other_user)
        response = self.client.post(
            reverse("brands:knowledge_save", args=[self.brand.pk]),
            {
                "knowledge_type": BrandKnowledge.KnowledgeType.STORY,
                "content": "Unauthorized update",
            },
        )
        self.assertEqual(response.status_code, 404)
        self.assertFalse(
            BrandKnowledge.objects.filter(
                brand=self.brand,
                content="Unauthorized update",
            ).exists()
        )

    def test_cannot_edit_another_users_knowledge(self):
        item = self.create_knowledge()
        self.client.force_login(self.other_user)
        response = self.client.post(
            reverse("brands:knowledge_update", args=[self.brand.pk, item.pk]),
            {
                "knowledge_type": BrandKnowledge.KnowledgeType.OTHER,
                "content": "Attempted takeover",
            },
        )
        self.assertEqual(response.status_code, 404)
        item.refresh_from_db()
        self.assertEqual(item.content, "A useful brand detail.")

    def test_cannot_remove_another_users_knowledge(self):
        item = self.create_knowledge()
        self.client.force_login(self.other_user)
        response = self.client.post(
            reverse("brands:knowledge_delete", args=[self.brand.pk, item.pk])
        )
        self.assertEqual(response.status_code, 404)
        item.refresh_from_db()
        self.assertTrue(item.is_active)

    def test_cannot_edit_inactive_knowledge(self):
        item = self.create_knowledge(is_active=False)
        response = self.client.get(
            reverse("brands:knowledge_update", args=[self.brand.pk, item.pk])
        )
        self.assertEqual(response.status_code, 404)


    def test_knowledge_delete_requires_post(self):
        item = self.create_knowledge()
        response = self.client.get(
            reverse("brands:knowledge_delete", args=[self.brand.pk, item.pk])
        )
        self.assertEqual(response.status_code, 405)
        item.refresh_from_db()
        self.assertTrue(item.is_active)

    def test_knowledge_edit_preserves_original_source(self):
        item = self.create_knowledge(source=BrandKnowledge.Source.WEBSITE)
        response = self.client.post(
            reverse("brands:knowledge_update", args=[self.brand.pk, item.pk]),
            {
                "knowledge_type": BrandKnowledge.KnowledgeType.STORY,
                "content": "Updated from verified website information.",
            },
        )
        self.assertEqual(response.status_code, 302)
        item.refresh_from_db()
        self.assertEqual(item.source, BrandKnowledge.Source.WEBSITE)
        self.assertEqual(item.content, "Updated from verified website information.")

    def test_knowledge_form_requires_non_whitespace_content(self):
        form = BrandKnowledgeForm(data={
            "knowledge_type": BrandKnowledge.KnowledgeType.STORY,
            "content": "   ",
        })
        self.assertFalse(form.is_valid())
        self.assertIn("content", form.errors)
