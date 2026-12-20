from io import BytesIO

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from docx import Document

from .models import ContentDraft


class DocumentExportTests(TestCase):
    def setUp(self):
        self.owner = get_user_model().objects.create_user(username="doc-owner")
        self.other = get_user_model().objects.create_user(username="doc-other")
        self.draft = ContentDraft.objects.create(
            owner=self.owner, title="Editable copy", topic="Workflow",
            package={"hook": "A useful opening", "caption": "Saved caption",
                     "carousel": [{"heading": "First slide", "body": "Exact copy"}],
                     "talking_head": {"script": "Speak naturally"},
                     "hashtags": [{"tags": ["#work"]}], "cta": "Save this"},
        )
        self.url = reverse("content:download_document", args=[self.draft.pk])

    def test_owner_downloads_editable_word_document(self):
        self.client.force_login(self.owner)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertIn(".docx", response["Content-Disposition"])
        self.assertEqual(response["Cache-Control"], "private, no-store")
        text = "\n".join(p.text for p in Document(BytesIO(response.content)).paragraphs)
        for value in ("Editable copy", "Saved caption", "Exact copy", "Speak naturally", "#work"):
            self.assertIn(value, text)

    def test_nonowner_cannot_download(self):
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(self.url).status_code, 404)

    def test_anonymous_cannot_download(self):
        self.assertEqual(self.client.get(self.url).status_code, 302)

    def test_post_not_supported(self):
        self.client.force_login(self.owner)
        self.assertEqual(self.client.post(self.url).status_code, 405)
