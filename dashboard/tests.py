from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse


User = get_user_model()


class DashboardAccessTests(TestCase):
    def test_dashboard_requires_authentication(self):
        response = self.client.get(reverse("home"))

        self.assertRedirects(
            response,
            f"{reverse('accounts:login')}?next={reverse('home')}",
        )

    def test_authenticated_user_sees_personalized_greeting(self):
        user = User.objects.create_user(
            username="dashboard_user",
            password="test-password-123",
            first_name="Taylor",
        )
        self.client.force_login(user)

        response = self.client.get(reverse("home"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Taylor")
        self.assertNotContains(response, "Good afternoon, James")
