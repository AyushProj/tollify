from unittest.mock import patch

from django.contrib.auth.models import User
from django.conf import settings
from django.core import signing
from django.test import TestCase
from django.utils.html import escape

from core.emails import EMAIL_VERIFY_SALT


class VerifyEmailTests(TestCase):
    def test_get_shows_confirmation_without_activation_and_post_activates(self):
        user = User.objects.create_user(
            username="verify@example.com",
            email="verify@example.com",
            password="x-Strong-pass-1",
        )
        user.is_active = False
        user.save(update_fields=["is_active"])
        token = signing.dumps({"uid": user.pk}, salt=EMAIL_VERIFY_SALT)
        verify_url = f"/api/auth/verify/?token={token}"

        with patch("core.views.send_welcome_email") as send_welcome_email:
            response = self.client.get(verify_url)

            user.refresh_from_db()
            self.assertEqual(response.status_code, 200)
            self.assertFalse(user.is_active)
            send_welcome_email.assert_not_called()
            self.assertContains(response, "Confirm your Tollify email")
            self.assertContains(response, "Press the button to finish creating your account.")
            self.assertContains(response, f'name="token" value="{escape(token)}"')

            response = self.client.post("/api/auth/verify/", {"token": token})

            user.refresh_from_db()
            self.assertRedirects(
                response,
                f"{settings.FRONTEND_URL}/?verified=1",
                fetch_redirect_response=False,
            )
            self.assertTrue(user.is_active)
            send_welcome_email.assert_called_once_with(user)
