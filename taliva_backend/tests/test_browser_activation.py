from html.parser import HTMLParser
from urllib.parse import urlencode

from django.contrib.auth.models import User
from django.test import TestCase, override_settings
from django.urls import reverse

from accounts.models import UserProfile
from accounts.tokens import make_activation_token


class _VisibleTextParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.text = []

    def handle_data(self, data):
        self.text.append(data)


@override_settings(TALIVA_PUBLIC_BASE_URL="https://activation.example.test")
class BrowserActivationTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="browser-activation@example.com",
            email="browser-activation@example.com",
            password="Strong-Taliva-123!",
            is_active=False,
        )
        self.profile = UserProfile.objects.create(
            user=self.user,
            role=UserProfile.Role.CUSTOMER,
            email_verified=False,
        )
        self.url = reverse("browser-account-activation")

    def activation_link(self, token=None):
        token = token or make_activation_token(self.user)
        return f"{self.url}?{urlencode({'token': token})}"

    @staticmethod
    def visible_text(response):
        parser = _VisibleTextParser()
        parser.feed(response.content.decode())
        return " ".join(parser.text)

    def test_get_shows_confirmation_without_activating_account(self):
        token = make_activation_token(self.user)
        response = self.client.get(self.activation_link(token))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["state"], "confirmation")
        self.assertFalse(response.wsgi_request.user.is_authenticated)
        self.assertTrue("Verify your email" in self.visible_text(response))
        self.assertTrue("Verify my account" in self.visible_text(response))
        self.user.refresh_from_db()
        self.profile.refresh_from_db()
        self.assertFalse(self.user.is_active)
        self.assertFalse(self.profile.email_verified)

        self.assertTrue(token not in self.visible_text(response))

    def test_post_with_valid_token_activates_account(self):
        token = make_activation_token(self.user)
        response = self.client.post(self.url, {"token": token})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["state"], "success")
        self.assertTrue("Your account is activated" in self.visible_text(response))
        self.user.refresh_from_db()
        self.profile.refresh_from_db()
        self.assertTrue(self.user.is_active)
        self.assertTrue(self.profile.email_verified)
        self.assertIsNotNone(self.profile.email_verified_at)

    def test_invalid_token_shows_friendly_message_without_activation(self):
        response = self.client.get(self.activation_link("invalid-token"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["state"], "activation_invalid")
        self.assertTrue("This link is invalid" in self.visible_text(response))
        self.user.refresh_from_db()
        self.assertFalse(self.user.is_active)

    @override_settings(ACCOUNT_ACTIVATION_TIMEOUT=-1)
    def test_expired_token_shows_friendly_message_without_activation(self):
        token = make_activation_token(self.user)
        response = self.client.get(self.activation_link(token))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["state"], "activation_expired")
        self.assertTrue("This link has expired" in self.visible_text(response))
        self.user.refresh_from_db()
        self.assertFalse(self.user.is_active)

    def test_already_activated_account_shows_friendly_message(self):
        self.user.is_active = True
        self.user.save(update_fields=["is_active"])
        self.profile.email_verified = True
        self.profile.save(update_fields=["email_verified"])
        token = make_activation_token(self.user)

        response = self.client.get(self.activation_link(token))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["state"], "activation_already_used")
        self.assertTrue("Your account is already activated" in self.visible_text(response))

    def test_post_with_invalid_token_does_not_activate_account(self):
        response = self.client.post(self.url, {"token": "invalid-token"})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["state"], "activation_invalid")
        self.assertTrue("This link is invalid" in self.visible_text(response))
        self.user.refresh_from_db()
        self.assertFalse(self.user.is_active)
