import hashlib
import json
from pathlib import Path

from app.outlook.reader import OutlookReader
from app.notion.emails import create_email, mark_processed
from app.ai.classifier import classify_email
from app.processors.router import route_email


PROCESSED_FILE = Path("data/processed_emails.json")


def clean_date(date):
    if not date:
        return None

    if len(date) >= 10 and date[4] == "-" and date[7] == "-":
        return date[:10]

    return None


def email_fingerprint(email):
    raw = (
        email["sender"]
        + "|"
        + email["subject"]
        + "|"
        + email["date"]
    )

    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def load_processed():
    if not PROCESSED_FILE.exists():
        return set()

    with open(PROCESSED_FILE, "r", encoding="utf-8") as f:
        return set(json.load(f))


def save_processed(processed):
    PROCESSED_FILE.parent.mkdir(parents=True, exist_ok=True)

    with open(PROCESSED_FILE, "w", encoding="utf-8") as f:
        json.dump(list(processed), f, indent=2)


def process_emails():
    reader = OutlookReader()
    emails = reader.get_emails()

    processed = load_processed()
    new_count = 0

    for email in emails:
        fingerprint = email_fingerprint(email)

        if fingerprint in processed:
            print(f"Skipped duplicate: {email['subject']}")
            continue

        try:
            category = classify_email(
                email["subject"],
                email["body"]
            )

            print(f"Classified: {email['subject']} -> {category}")

            notion_page = create_email(
                name=email["subject"],
                sender=email["sender"],
                date=clean_date(email["date"]),
                category=category,
                processed=False,
                attachments=email.get("attachments", [])
            )

            routed_email = email.copy()
            routed_email["date"] = clean_date(email["date"])

            routed_page = route_email(routed_email, category)

            if routed_page:
                print(f"Routed to: {category}")

            mark_processed(notion_page["id"])

            processed.add(fingerprint)
            new_count += 1

        except Exception as error:
            print(f"ERROR processing '{email['subject']}': {error}")

    save_processed(processed)

    print(f"New emails processed: {new_count}")


if __name__ == "__main__":
    process_emails()
