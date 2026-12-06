from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse


User = get_user_model()


@override_settings(PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"])
class AuthenticationViewTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="auth_tester",
            password="Strong-test-password-123",
            email="tester@example.com",
        )

    def test_login_page_is_available(self):
        response = self.client.get(reverse("accounts:login"))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "registration/login.html")
        self.assertContains(response, reverse("accounts:register"))
        self.assertContains(response, "wb-brand-lockup")
        self.assertContains(response, "favicon.svg")

    def test_valid_login_redirects_to_dashboard(self):
        response = self.client.post(
            reverse("accounts:login"),
            {
                "username": "auth_tester",
                "password": "Strong-test-password-123",
            },
        )

        self.assertRedirects(response, reverse("home"))
        self.assertTrue(response.wsgi_request.user.is_authenticated)

    def test_authenticated_session_keepalive_returns_json_and_refreshes_cookie(self):
        self.client.force_login(self.user)

        response = self.client.get(reverse("accounts:session_keepalive"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"authenticated": True})
        self.assertEqual(response["Cache-Control"], "no-store, private")
        self.assertIn("sessionid", response.cookies)
        self.assertEqual(
            int(response.cookies["sessionid"]["max-age"]),
            60 * 60 * 24 * 14,
        )
        self.assertEqual(int(self.client.session["_auth_user_id"]), self.user.pk)

    def test_anonymous_session_keepalive_returns_401_without_login_redirect(self):
        response = self.client.get(reverse("accounts:session_keepalive"))

        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.json()["authenticated"], False)
        self.assertNotIn("Location", response)

    def test_session_keepalive_rejects_non_get_requests(self):
        self.client.force_login(self.user)

        response = self.client.post(reverse("accounts:session_keepalive"))

        self.assertEqual(response.status_code, 405)

    def test_logout_requires_post_and_ends_session(self):
        self.client.force_login(self.user)

        response = self.client.post(reverse("accounts:logout"))

        self.assertRedirects(response, reverse("accounts:login"))
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_logout_does_not_accept_get(self):
        self.client.force_login(self.user)

        response = self.client.get(reverse("accounts:logout"))

        self.assertEqual(response.status_code, 405)
        self.assertIn("_auth_user_id", self.client.session)


@override_settings(PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"])
class RegistrationViewTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="existing_member",
            email="tester@example.com",
            password="Strong-test-password-123",
        )

    def valid_registration_data(self, **overrides):
        data = {
            "username": "new_member",
            "first_name": "New",
            "email": "new.member@example.com",
            "password1": "A-strong-password-492!",
            "password2": "A-strong-password-492!",
        }
        data.update(overrides)
        return data

    def test_registration_page_is_available(self):
        response = self.client.get(reverse("accounts:register"))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "registration/register.html")

    def test_valid_registration_creates_user_and_logs_them_in(self):
        response = self.client.post(
            reverse("accounts:register"),
            self.valid_registration_data(),
        )

        user = User.objects.get(username="new_member")
        self.assertEqual(user.email, "new.member@example.com")
        self.assertEqual(user.first_name, "New")
        self.assertTrue(user.check_password("A-strong-password-492!"))
        self.assertRedirects(response, reverse("home"))
        self.assertEqual(int(self.client.session["_auth_user_id"]), user.pk)

    def test_registration_rejects_duplicate_email_case_insensitively(self):
        response = self.client.post(
            reverse("accounts:register"),
            self.valid_registration_data(email="TESTER@example.com"),
        )

        self.assertEqual(response.status_code, 200)
        self.assertFormError(
            response.context["form"],
            "email",
            "An account with this email address already exists.",
        )
        self.assertFalse(User.objects.filter(username="new_member").exists())

    def test_registration_rejects_mismatched_passwords(self):
        response = self.client.post(
            reverse("accounts:register"),
            self.valid_registration_data(password2="Different-password-123!"),
        )

        self.assertEqual(response.status_code, 200)
        self.assertFormError(
            response.context["form"],
            "password2",
            "The two password fields didn’t match.",
        )
        self.assertFalse(User.objects.filter(username="new_member").exists())

    def test_authenticated_user_is_redirected_away_from_registration(self):
        self.client.force_login(self.user)

        response = self.client.get(reverse("accounts:register"))

        self.assertRedirects(response, reverse("home"))
