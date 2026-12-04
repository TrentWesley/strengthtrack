from django.test import TestCase
from django.urls import reverse


class LoginRequiredTests(TestCase):
    def test_app_pages_require_login_except_login_and_registration(self):
        login_url = reverse("accounts:login")
        protected = [
            reverse("training:workout"),
            reverse("training:history"),
            reverse("training:exercises"),
            reverse("accounts:account"),
            reverse("accounts:password-change"),
            reverse("accounts:delete"),
        ]
        for url in protected:
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertRedirects(
                    response, f"{login_url}?next={url}", fetch_redirect_response=False
                )

        for url in (login_url, reverse("accounts:register")):
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 200)
