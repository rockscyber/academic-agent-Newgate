import os

import requests
from dotenv import load_dotenv

load_dotenv()

TELEGRAM_API_URL = "https://api.telegram.org"


def build_new_email_message(category, subject, attachment_count):
    """Build the concise notification text for a processed email.

    Only user-facing fields are included: no Notion page ids, conversation
    ids, fingerprints, tokens, or raw email bodies.
    """
    lines = [
        "📩 New school email",
        f"Category: {category}",
        f"Subject: {subject}",
    ]

    if attachment_count:
        label = "attachment" if attachment_count == 1 else "attachments"
        lines.append(f"📎 {attachment_count} {label}")

    return "\n".join(lines)


def send_new_email_notification(category, subject, attachments):
    """Notify the allowed Telegram user about a processed email.

    Reuses the same bot token and TELEGRAM_ALLOWED_USER_ID configuration as
    app/telegram/bot.py (the same single bot). Returns True if the message
    was delivered, False otherwise. Never raises: the notification is a side
    effect and must never break email processing.
    """
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    chat_id = os.getenv("TELEGRAM_ALLOWED_USER_ID")

    if not token or not chat_id:
        print(
            "Telegram notification skipped: TELEGRAM_BOT_TOKEN or "
            "TELEGRAM_ALLOWED_USER_ID is missing."
        )
        return False

    text = build_new_email_message(
        category,
        subject,
        len(attachments) if attachments else 0,
    )

    try:
        response = requests.post(
            f"{TELEGRAM_API_URL}/bot{token}/sendMessage",
            json={
                "chat_id": chat_id,
                "text": text,
            },
            timeout=10,
        )
        response.raise_for_status()
    except Exception as error:
        print(f"Telegram notification failed: {error}")
        return False

    print("Telegram notification sent.")
    return True