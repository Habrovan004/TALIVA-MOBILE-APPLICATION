from html.parser import HTMLParser
from types import SimpleNamespace
from urllib.parse import parse_qs, urlsplit

from django.core import mail
from django.test import SimpleTestCase, override_settings

from accounts.activation_email import send_activation_email


class _AnchorParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self._href = None
        self._text = []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self._href = dict(attrs).get("href")
            self._text = []

    def handle_data(self, data):
        if self._href is not None:
            self._text.append(data)

    def handle_endtag(self, tag):
        if tag == "a" and self._href is not None:
            self.links.append((self._href, "".join(self._text).strip()))
            self._href = None
            self._text = []


@override_settings(
    EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
    TALIVA_PUBLIC_BASE_URL="https://activation.example.test",
    ACCOUNT_ACTIVATION_TIMEOUT=86400,
)
class ActivationEmailTests(SimpleTestCase):
    def setUp(self):
        mail.outbox.clear()

    def test_html_button_uses_browser_activation_url_not_custom_scheme(self):
        user = SimpleNamespace(pk=41, email="customer@example.com")
        send_activation_email(user)

        message = mail.outbox[0]
        self.assertEqual(len(message.alternatives), 1)
        html_body, mime_type = message.alternatives[0]
        self.assertEqual(mime_type, "text/html")

        parser = _AnchorParser()
        parser.feed(html_body)
        button_links = [href for href, text in parser.links if text == "Verify email"]
        self.assertEqual(len(button_links), 1)

        button_url = button_links[0]
        parsed_url = urlsplit(button_url)
        self.assertEqual(parsed_url.scheme, "https")
        self.assertEqual(parsed_url.netloc, "activation.example.test")
        self.assertEqual(parsed_url.path, "/accounts/activate/")
        self.assertTrue(parse_qs(parsed_url.query).get("token"))
        self.assertTrue(not button_url.startswith("taliva:"))
        self.assertTrue(button_url in message.body)
        self.assertTrue("24 hours" in message.body)

    def test_plain_text_alternative_contains_the_same_activation_url(self):
        user = SimpleNamespace(pk=42, email="customer@example.com")
        send_activation_email(user)

        message = mail.outbox[0]
        html_body, _ = message.alternatives[0]
        parser = _AnchorParser()
        parser.feed(html_body)
        button_url = next(href for href, text in parser.links if text == "Verify email")

        self.assertTrue(button_url in message.body)
        self.assertTrue("24 hours" in message.body)
