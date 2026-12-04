"""Phase 1 app shell: tabs, header, vendored assets, and CSRF for htmx."""

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

User = get_user_model()


class AppShellTests(TestCase):
    def setUp(self):
        self.client.force_login(
            User.objects.create_user("lifter@example.com", "x-pass-2026!")
        )

    def test_root_redirects_to_workout_tab(self):
        self.assertRedirects(self.client.get("/"), reverse("training:workout"))

    def test_each_tab_renders_with_its_tab_marked_active(self):
        for name in ("workout", "history", "exercises"):
            with self.subTest(tab=name):
                response = self.client.get(reverse(f"training:{name}"))
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, 'aria-current="page"', count=1)
                self.assertContains(
                    response,
                    f'href="{reverse(f"training:{name}")}" aria-current="page"',
                )

    def test_layout_uses_vendored_assets_and_sends_csrf_header_for_htmx(self):
        response = self.client.get(reverse("training:workout"))
        self.assertContains(response, 'data-bs-theme="dark"')
        self.assertContains(response, "vendor/bootstrap-5.3.9/bootstrap.min.css")
        self.assertContains(response, "vendor/htmx-2.0.11/htmx.min.js")
        self.assertContains(response, "X-CSRFToken")
        self.assertContains(response, 'name="viewport"')
        self.assertNotContains(response, "cdn.jsdelivr")
