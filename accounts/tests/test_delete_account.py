from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

User = get_user_model()
PASSWORD = "squat-bench-dead-2026"


class DeleteAccountTests(TestCase):
    def test_account_deletion_requires_the_correct_password(self):
        user = User.objects.create_user("lifter@example.com", PASSWORD)
        self.client.force_login(user)
        url = reverse("accounts:delete")

        # A wrong password is refused: the account remains and an error is shown.
        response = self.client.post(url, {"password": "not-my-password"})
        self.assertTrue(User.objects.filter(pk=user.pk).exists())
        self.assertTrue(response.context["form"].errors.get("password"))

        # The correct password deletes the account, logs out, and goes to login.
        response = self.client.post(url, {"password": PASSWORD})
        self.assertFalse(User.objects.filter(pk=user.pk).exists())
        self.assertRedirects(response, reverse("accounts:login"))
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_deletion_message_shows_on_login_page_and_not_after_next_login(self):
        # Regression: found during Phase 1 manual verification. The message was
        # not shown on the login page and appeared on the Workout tab after the
        # next login instead.
        user = User.objects.create_user("lifter@example.com", PASSWORD)
        self.client.force_login(user)
        response = self.client.post(
            reverse("accounts:delete"), {"password": PASSWORD}, follow=True
        )
        self.assertContains(response, "Your account has been deleted.")

        other = User.objects.create_user("other@example.com", PASSWORD)
        self.client.force_login(other)
        response = self.client.get(reverse("training:workout"))
        self.assertNotContains(response, "Your account has been deleted.")
