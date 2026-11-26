from django.test import SimpleTestCase, override_settings
from rest_framework.test import APIClient

from config.settings import parse_comma_separated_hosts


class AllowedHostsConfigurationTests(SimpleTestCase):
    def test_comma_separated_hosts_are_trimmed_and_empty_items_ignored(self):
        self.assertEqual(
            parse_comma_separated_hosts(" localhost, 127.0.0.1, ,192.168.1.3 "),
            ["localhost", "127.0.0.1", "192.168.1.3"],
        )

    @override_settings(
        ALLOWED_HOSTS=["localhost", "127.0.0.1", "192.168.1.3"]
    )
    def test_local_development_hosts_are_accepted_with_port(self):
        client = APIClient()

        for host in ("localhost", "127.0.0.1", "192.168.1.3"):
            with self.subTest(host=host):
                response = client.get(
                    "/api/v1/health/",
                    HTTP_HOST=f"{host}:8000",
                )
                self.assertEqual(response.status_code, 200)

    @override_settings(
        ALLOWED_HOSTS=["localhost", "127.0.0.1", "192.168.1.3"]
    )
    def test_unlisted_host_is_rejected(self):
        response = APIClient().get(
            "/api/v1/health/",
            HTTP_HOST="untrusted.example:8000",
        )

        self.assertEqual(response.status_code, 400)
