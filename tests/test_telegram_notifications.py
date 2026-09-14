import os
import unittest
from unittest.mock import MagicMock, patch

from app.telegram import notify


class BuildNewEmailMessageTests(unittest.TestCase):
    def test_message_contains_category_subject_and_attachment_count(self):
        message = notify.build_new_email_message("Support de cours", "Analyse 3", 1)

        self.assertEqual(
            message,
            "📩 New school email\n"
            "Category: Support de cours\n"
            "Subject: Analyse 3\n"
            "📎 1 attachment",
        )

    def test_message_pluralizes_multiple_attachments(self):
        message = notify.build_new_email_message("TD", "Analyse 3", 2)

        self.assertIn("📎 2 attachments", message)

    def test_message_omits_attachment_line_without_attachments(self):
        message = notify.build_new_email_message(
            "Examen / contrôle",
            "Conception des systèmes d'information",
            0,
        )

        self.assertNotIn("📎", message)
        self.assertNotIn("attachment", message)

    def test_message_contains_only_safe_fields(self):
        message = notify.build_new_email_message("TD", "Analyse 3", 3)

        allowed_prefixes = ("📩", "Category:", "Subject:", "📎")
        for line in message.splitlines():
            self.assertTrue(line.startswith(allowed_prefixes), line)


class SendNewEmailNotificationTests(unittest.TestCase):
    ENV = {
        "TELEGRAM_BOT_TOKEN": "test-token",
        "TELEGRAM_ALLOWED_USER_ID": "42",
    }

    def test_sends_message_to_allowed_user_via_existing_bot_token(self):
        response = MagicMock()
        response.raise_for_status.return_value = None

        with patch.dict(os.environ, self.ENV), \
             patch.object(notify.requests, "post", return_value=response) as post:
            result = notify.send_new_email_notification(
                "TD",
                "Analyse 3",
                ["td1.pdf", "td2.pdf"],
            )

        self.assertTrue(result)
        self.assertEqual(
            post.call_args.args[0],
            "https://api.telegram.org/bottest-token/sendMessage",
        )
        self.assertEqual(
            post.call_args.kwargs["json"],
            {
                "chat_id": "42",
                "text": "📩 New school email\n"
                        "Category: TD\n"
                        "Subject: Analyse 3\n"
                        "📎 2 attachments",
            },
        )

    def test_returns_false_when_telegram_api_fails(self):
        with patch.dict(os.environ, self.ENV), \
             patch.object(notify.requests, "post", side_effect=Exception("network down")):
            result = notify.send_new_email_notification("TD", "Analyse 3", [])

        self.assertFalse(result)

    def test_sends_nothing_when_credentials_are_missing(self):
        env_without_credentials = {
            key: value
            for key, value in os.environ.items()
            if key not in ("TELEGRAM_BOT_TOKEN", "TELEGRAM_ALLOWED_USER_ID")
        }

        with patch.dict(os.environ, env_without_credentials, clear=True), \
             patch.object(notify.requests, "post") as post:
            result = notify.send_new_email_notification("TD", "Analyse 3", [])

        self.assertFalse(result)
        post.assert_not_called()


if __name__ == "__main__":
    unittest.main()