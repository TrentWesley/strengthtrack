"""Regular (non-TDD) tests for the remaining Phase 1 account requirements."""

from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

User = get_user_model()
PASSWORD = "squat-bench-dead-2026"


def register(
    client, email="lifter@example.com", password1=PASSWORD, password2=PASSWORD
):
    return client.post(
        reverse("accounts:register"),
        {"email": email, "password1": password1, "password2": password2},
    )


class RegistrationTests(TestCase):
    def test_successful_registration_logs_in_and_opens_workout_tab(self):
        response = register(self.client)
        self.assertRedirects(response, reverse("training:workout"))
        user = User.objects.get()
        self.assertEqual(int(self.client.session["_auth_user_id"]), user.pk)

    def test_password_validators_apply(self):
        for password, reason in [
            ("short1", "too short"),
            ("password123", "too common"),
            ("4815162342", "entirely numeric"),
        ]:
            with self.subTest(reason=reason):
                response = register(self.client, password1=password, password2=password)
                self.assertTrue(response.context["form"].errors.get("password2"))
        self.assertEqual(User.objects.count(), 0)

    def test_mismatched_passwords_are_rejected(self):
        response = register(self.client, password2=PASSWORD + "x")
        self.assertTrue(response.context["form"].errors.get("password2"))
        self.assertEqual(User.objects.count(), 0)

    def test_invalid_email_is_rejected(self):
        response = register(self.client, email="not-an-email")
        self.assertTrue(response.context["form"].errors.get("email"))


class LoginLogoutTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("lifter@example.com", PASSWORD)

    def test_wrong_credentials_show_one_generic_error(self):
        for email, password in [
            ("lifter@example.com", "wrong"),
            ("nobody@example.com", PASSWORD),
        ]:
            with self.subTest(email=email):
                response = self.client.post(
                    reverse("accounts:login"), {"username": email, "password": password}
                )
                form = response.context["form"]
                self.assertTrue(form.non_field_errors())
                self.assertFalse(form.errors.get("username"))
                self.assertNotIn("_auth_user_id", self.client.session)

    def test_login_redirects_to_workout_tab(self):
        response = self.client.post(
            reverse("accounts:login"),
            {"username": "lifter@example.com", "password": PASSWORD},
        )
        self.assertRedirects(response, reverse("training:workout"))

    def test_logout_requires_post(self):
        self.client.force_login(self.user)
        self.assertEqual(self.client.get(reverse("accounts:logout")).status_code, 405)
        self.assertIn("_auth_user_id", self.client.session)

        response = self.client.post(reverse("accounts:logout"))
        self.assertRedirects(response, reverse("accounts:login"))
        self.assertNotIn("_auth_user_id", self.client.session)


class PasswordChangeTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("lifter@example.com", PASSWORD)
        self.client.force_login(self.user)
        self.url = reverse("accounts:password-change")

    def test_wrong_current_password_is_rejected(self):
        response = self.client.post(
            self.url,
            {
                "old_password": "wrong",
                "new_password1": "deadlift-day-99",
                "new_password2": "deadlift-day-99",
            },
        )
        self.assertTrue(response.context["form"].errors.get("old_password"))
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password(PASSWORD))

    def test_change_keeps_user_logged_in_and_new_password_works(self):
        response = self.client.post(
            self.url,
            {
                "old_password": PASSWORD,
                "new_password1": "deadlift-day-99",
                "new_password2": "deadlift-day-99",
            },
        )
        self.assertRedirects(response, reverse("accounts:account"))
        self.assertEqual(self.client.get(reverse("training:workout")).status_code, 200)
        self.client.logout()
        self.assertTrue(
            self.client.login(username="lifter@example.com", password="deadlift-day-99")
        )


class DeleteAccountExtraTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("lifter@example.com", PASSWORD)

    def test_get_only_shows_confirmation(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse("accounts:delete"))
        self.assertEqual(response.status_code, 200)
        self.assertTrue(User.objects.filter(pk=self.user.pk).exists())

    def test_anonymous_post_deletes_nothing(self):
        response = self.client.post(reverse("accounts:delete"), {"password": PASSWORD})
        self.assertEqual(response.status_code, 302)
        self.assertTrue(User.objects.filter(pk=self.user.pk).exists())

    def test_deleting_one_account_leaves_others(self):
        other = User.objects.create_user("other@example.com", PASSWORD)
        self.client.force_login(self.user)
        self.client.post(reverse("accounts:delete"), {"password": PASSWORD})
        self.assertTrue(User.objects.filter(pk=other.pk).exists())


class SessionSettingsTests(TestCase):
    def test_login_lasts_a_fixed_thirty_days(self):
        self.assertEqual(settings.SESSION_COOKIE_AGE, 30 * 24 * 60 * 60)
        self.assertFalse(settings.SESSION_EXPIRE_AT_BROWSER_CLOSE)
        self.assertFalse(settings.SESSION_SAVE_EVERY_REQUEST)


class AdminTests(TestCase):
    def test_admin_can_open_user_list_and_add_form(self):
        admin_user = User.objects.create_superuser("admin@example.com", PASSWORD)
        self.client.force_login(admin_user)
        self.assertEqual(
            self.client.get(reverse("admin:accounts_user_changelist")).status_code, 200
        )
        self.assertEqual(
            self.client.get(reverse("admin:accounts_user_add")).status_code, 200
        )
        url = reverse("admin:accounts_user_change", args=[admin_user.pk])
        self.assertEqual(self.client.get(url).status_code, 200)
