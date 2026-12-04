from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse

User = get_user_model()
PASSWORD = "squat-bench-dead-2026"


class EmailIdentityTests(TestCase):
    def test_email_is_case_insensitive_for_registration_and_login(self):
        # Registering stores the email lowercased.
        self.client.post(
            reverse("accounts:register"),
            {
                "email": "Trent@Example.com",
                "password1": PASSWORD,
                "password2": PASSWORD,
            },
        )
        self.assertEqual(
            list(User.objects.values_list("email", flat=True)), ["trent@example.com"]
        )

        # The same address in different case is rejected as a duplicate.
        self.client.logout()
        response = self.client.post(
            reverse("accounts:register"),
            {
                "email": "TRENT@example.COM",
                "password1": PASSWORD,
                "password2": PASSWORD,
            },
        )
        self.assertEqual(User.objects.count(), 1)
        self.assertTrue(response.context["form"].errors.get("email"))

        # Logging in works with any capitalization.
        self.assertTrue(
            self.client.login(username="tReNt@EXAMPLE.com", password=PASSWORD)
        )

    def test_database_rejects_emails_that_differ_only_in_case(self):
        User.objects.create_user("trent@example.com", PASSWORD)
        # bulk_create skips save() and form validation, so only the database
        # constraint can stop this case-only duplicate.
        with self.assertRaises(IntegrityError), transaction.atomic():
            User.objects.bulk_create([User(email="Trent@Example.com", password="x")])
        self.assertEqual(User.objects.count(), 1)

    def test_manager_and_save_store_emails_lowercased(self):
        user = User.objects.create_user("  Lifter@Example.COM ", PASSWORD)
        self.assertEqual(user.email, "lifter@example.com")
        user.email = "LIFTER@example.com"
        user.save()
        user.refresh_from_db()
        self.assertEqual(user.email, "lifter@example.com")
