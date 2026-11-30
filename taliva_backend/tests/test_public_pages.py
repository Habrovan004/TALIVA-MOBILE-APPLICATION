from django.test import Client, SimpleTestCase


class PublicPageAccessTests(SimpleTestCase):
    def test_anonymous_admin_login_is_a_page_not_a_self_redirect(self):
        response = self.client.get("/admin/login/")

        self.assertEqual(response.status_code, 200)
        self.assertNotIn("Location", response.headers)
        self.assertContains(response, "Log in")

    def test_private_admin_index_still_redirects_to_login(self):
        response = self.client.get("/admin/")

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.headers["Location"], "/admin/login/?next=/admin/")

    def test_admin_login_keeps_csrf_protection(self):
        client = Client(enforce_csrf_checks=True)

        response = client.get("/admin/login/")
        self.assertEqual(response.status_code, 200)
        self.assertIn("csrftoken", client.cookies)

        rejected = client.post(
            "/admin/login/",
            {"username": "nobody", "password": "invalid"},
        )
        self.assertEqual(rejected.status_code, 403)
