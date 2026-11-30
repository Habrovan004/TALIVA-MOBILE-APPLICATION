from django.test import SimpleTestCase

from config.email_settings import CONSOLE_BACKEND, SMTP_BACKEND, email_settings_from_environment


class EmailSettingsTests(SimpleTestCase):
    def test_configured_credentials_select_gmail_smtp_and_safe_defaults(self):
        email = email_settings_from_environment(
            {
                "EMAIL_BACKEND": CONSOLE_BACKEND,
                "EMAIL_HOST_USER": "person@example.com",
                "EMAIL_HOST_PASSWORD": "secret-test-value",
            }
        )

        self.assertEqual(email["EMAIL_BACKEND"], SMTP_BACKEND)
        self.assertEqual(email["EMAIL_HOST"], "smtp.gmail.com")
        self.assertEqual(email["EMAIL_PORT"], 587)
        self.assertTrue(email["EMAIL_USE_TLS"])
        self.assertFalse(email["EMAIL_USE_SSL"])
        self.assertTrue(email["EMAIL_HOST_USER"])
        self.assertTrue(email["EMAIL_HOST_PASSWORD"])
        self.assertEqual(email["DEFAULT_FROM_EMAIL"], "person@example.com")

    def test_explicit_smtp_configuration_is_loaded_and_parsed(self):
        email = email_settings_from_environment(
            {
                "EMAIL_BACKEND": SMTP_BACKEND,
                "EMAIL_HOST": "smtp.gmail.com",
                "EMAIL_PORT": "465",
                "EMAIL_USE_TLS": "off",
                "EMAIL_USE_SSL": "ON",
                "EMAIL_HOST_USER": "person@example.com",
                "EMAIL_HOST_PASSWORD": "secret-test-value",
                "DEFAULT_FROM_EMAIL": "sender@example.com",
            }
        )

        self.assertEqual(email["EMAIL_BACKEND"], SMTP_BACKEND)
        self.assertEqual(email["EMAIL_HOST"], "smtp.gmail.com")
        self.assertEqual(email["EMAIL_PORT"], 465)
        self.assertFalse(email["EMAIL_USE_TLS"])
        self.assertTrue(email["EMAIL_USE_SSL"])
        self.assertEqual(email["DEFAULT_FROM_EMAIL"], "sender@example.com")

    def test_missing_credentials_keep_safe_console_development_defaults(self):
        email = email_settings_from_environment({})

        self.assertEqual(email["EMAIL_BACKEND"], CONSOLE_BACKEND)
        self.assertEqual(email["EMAIL_HOST"], "localhost")
        self.assertEqual(email["EMAIL_PORT"], 25)
        self.assertFalse(email["EMAIL_USE_TLS"])
        self.assertFalse(email["EMAIL_USE_SSL"])
        self.assertEqual(email["DEFAULT_FROM_EMAIL"], "no-reply@taliva.local")

    def test_smtp_is_not_silently_disabled_by_console_selection_with_credentials(self):
        email = email_settings_from_environment(
            {
                "EMAIL_BACKEND": CONSOLE_BACKEND,
                "EMAIL_HOST_USER": "person@example.com",
                "EMAIL_HOST_PASSWORD": "secret-test-value",
                "EMAIL_HOST": "smtp.gmail.com",
                "EMAIL_PORT": "587",
                "EMAIL_USE_TLS": "true",
            }
        )

        self.assertEqual(email["EMAIL_BACKEND"], SMTP_BACKEND)
        self.assertEqual(email["EMAIL_PORT"], 587)
        self.assertTrue(email["EMAIL_USE_TLS"])

    def test_invalid_port_and_conflicting_encryption_are_rejected(self):
        with self.assertRaisesMessage(ValueError, "EMAIL_PORT must be an integer"):
            email_settings_from_environment({"EMAIL_PORT": "smtp"})
        with self.assertRaisesMessage(ValueError, "cannot both be enabled"):
            email_settings_from_environment({"EMAIL_USE_TLS": "true", "EMAIL_USE_SSL": "true"})
