from django.test import TestCase
from rest_framework.test import APIClient


class ApiExceptionTests(TestCase):
    def test_validation_errors_use_consistent_shape(self):
        response = APIClient().post(
            "/api/v1/auth/register/",
            {"email": "not-an-email", "password": "short"},
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["code"], "validation_error")
        self.assertIn("fields", response.json())
