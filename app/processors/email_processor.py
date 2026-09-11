import hashlib
import json
from pathlib import Path

from app.outlook.reader import OutlookReader
from app.notion.emails import create_email, mark_processed
from app.notion.files import upload_file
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
    conversation_id = email.get("conversation_id")

    if conversation_id:
        return hashlib.sha256(
            conversation_id.encode("utf-8")
        ).hexdigest()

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


def attach_files_to_page(page_id, upload_ids, property_name="File"):
    from app.notion.client import notion

    files = [
        {
            "type": "file_upload",
            "file_upload": {
                "id": upload_id
            }
        }
        for upload_id in upload_ids
    ]

    return notion.pages.update(
        page_id=page_id,
        properties={
            property_name: {
                "files": files
            }
        }
    )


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
                processed=False
            )

            routed_email = email.copy()
            routed_email["date"] = clean_date(email["date"])

            routed_page = route_email(routed_email, category)

            if routed_page:
                print(f"Routed to: {category}")

                downloaded = []

                if email.get("conversation_id") and email.get("attachments"):
                    downloaded = reader.download_email_attachments(
                        email["conversation_id"]
                    )

                upload_ids = []

                for file_path in downloaded:
                    print(f"Uploading to Notion: {file_path}")

                    upload_result = upload_file(file_path)
                    upload_ids.append(upload_result["id"])

                    print(f"Uploaded: {Path(file_path).name}")

                if upload_ids:
                    attach_files_to_page(
                        routed_page["id"],
                        upload_ids
                    )
                    print(f"Attached {len(upload_ids)} file(s) to Notion")

            mark_processed(notion_page["id"])

            processed.add(fingerprint)
            new_count += 1

        except Exception as error:
            print(f"ERROR processing '{email['subject']}': {error}")

    save_processed(processed)

    print(f"New emails processed: {new_count}")


if __name__ == "__main__":
    process_emails()
