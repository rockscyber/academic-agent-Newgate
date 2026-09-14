import hashlib
import json
import re
import unicodedata
from datetime import datetime
from pathlib import Path

from app.outlook.reader import OutlookReader
from app.notion.emails import create_email, mark_processed
from app.notion.files import upload_file
from app.ai.classifier import classify_email, extract_email_info
from app.processors.router import route_email
from app.telegram.notify import send_new_email_notification


# Anchored to the project root so every processor run (including
# background or scheduled launches with a different working directory)
# reads and writes the same processed-state file.
BASE_DIR = Path(__file__).resolve().parents[2]
PROCESSED_FILE = BASE_DIR / "data" / "processed_emails.json"
FILE_ATTACHMENT_CATEGORIES = {"Support de cours", "TD", "TP"}
DATE_FORMATS = ("%Y-%m-%d", "%d/%m/%Y")
SUBJECT_STOP_WORDS = {
    "and", "des", "les", "the", "for", "avec", "de", "la", "le",
}


def clean_date(date):
    if not date:
        return None

    formats = [
        "%a %m/%d/%Y %H:%M",
        "%a %-m/%-d/%Y %H:%M",
    ]

    for fmt in formats:
        try:
            return datetime.strptime(date, fmt).date().isoformat()
        except ValueError:
            pass

    if len(date) >= 10 and date[4] == "-" and date[7] == "-":
        return date[:10]

    return None


def normalize_text(value):
    value = unicodedata.normalize("NFKD", value or "")
    value = "".join(char for char in value if not unicodedata.combining(char))
    value = value.lower().replace("_", " ").replace("-", " ")
    return " ".join(re.findall(r"[a-z0-9]+", value))


def subject_numbers(text):
    return set(re.findall(r"\d+", normalize_text(text)))


def resolve_subject_id(subject_text, evidence_text):
    from app.telegram.tools import list_database, get_title

    subjects = list_database("subjects")
    evidence = normalize_text(evidence_text)
    evidence_tokens = set(evidence.split())
    evidence_numbers = subject_numbers(evidence_text)
    candidates = []

    for subject in subjects:
        name = get_title(subject)
        normalized_name = normalize_text(name)

        if not normalized_name:
            continue

        name_numbers = subject_numbers(name)
        if name_numbers and evidence_numbers and not name_numbers & evidence_numbers:
            continue

        if normalized_name in evidence:
            candidates.append(subject)
            continue

        significant_tokens = [
            token
            for token in normalized_name.split()
            if len(token) >= 5 and token not in SUBJECT_STOP_WORDS
        ]

        if any(token in evidence_tokens for token in significant_tokens):
            candidates.append(subject)

    if len(candidates) == 1:
        return candidates[0]["id"]

    if subject_text:
        print(
            "Subject left unresolved because the email evidence was "
            f"ambiguous or insufficient: {subject_text}"
        )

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
        return {"completed": set(), "pending": {}}

    with open(PROCESSED_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)

    if isinstance(data, list):
        return {"completed": set(data), "pending": {}}

    return {
        "completed": set(data.get("completed", [])),
        "pending": data.get("pending", {}),
    }


def save_processed(processed):
    PROCESSED_FILE.parent.mkdir(parents=True, exist_ok=True)

    with open(PROCESSED_FILE, "w", encoding="utf-8") as f:
        json.dump(
            {
                "completed": sorted(processed["completed"]),
                "pending": processed["pending"],
            },
            f,
            indent=2,
        )


def normalize_extracted_date(value, field_name):
    if value is None:
        return None

    if not isinstance(value, str):
        print(f"Invalid extracted {field_name}: {value!r}")
        return None

    for date_format in DATE_FORMATS:
        try:
            return datetime.strptime(value.strip(), date_format).date().isoformat()
        except ValueError:
            pass

    print(f"Invalid extracted {field_name}: {value!r}")
    return None


def validate_extracted_dates(info):
    info = info.copy()
    info["deadline"] = normalize_extracted_date(
        info.get("deadline"),
        "deadline",
    )
    info["exam_date"] = normalize_extracted_date(
        info.get("exam_date"),
        "exam date",
    )
    return info


def build_email_evidence(email):
    return " ".join(
        part
        for part in [
            email.get("subject", ""),
            email.get("body", ""),
            *email.get("attachments", []),
        ]
        if part
    )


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

        if fingerprint in processed["completed"]:
            print(f"Skipped duplicate: {email['subject']}")
            continue

        try:
            category = classify_email(
                email["subject"],
                email["body"],
                email.get("attachments"),
            )

            print(f"Classified: {email['subject']} -> {category}")

            info = validate_extracted_dates(extract_email_info(
                email["subject"],
                email["body"],
                category,
                email.get("attachments"),
            ))

            print(f"Extracted: {info}")

            subject_id = resolve_subject_id(
                info.get("subject"),
                build_email_evidence(email),
            )

            info["subject_id"] = subject_id

            print(f"Resolved subject ID: {subject_id}")

            checkpoint = processed["pending"].get(fingerprint)

            if checkpoint:
                notion_page = {"id": checkpoint["email_page_id"]}
                routed_page = (
                    {"id": checkpoint["routed_page_id"]}
                    if checkpoint.get("routed_page_id")
                    else None
                )
            else:
                notion_page = create_email(
                    name=email["subject"],
                    sender=email["sender"],
                    date=clean_date(email["date"]),
                    category=category,
                    processed=False
                )
                checkpoint = {
                    "email_page_id": notion_page["id"],
                    "routed_page_id": None,
                    "route_complete": False,
                    "attachments_complete": False,
                }
                processed["pending"][fingerprint] = checkpoint
                save_processed(processed)

            routed_email = email.copy()
            routed_email["date"] = clean_date(email["date"])

            if not checkpoint["route_complete"]:
                if category == "Examen / contrôle":
                    routed_page = __import__("app.notion.exams", fromlist=["create_exam"]).create_exam(
                        name=info.get("subject") or email["subject"],
                        subject_id=info.get("subject_id"),
                        date=info.get("exam_date"),
                        exam_type=info.get("type") or "Exam"
                    )
                else:
                    routed_page = route_email(routed_email, category, info)

                checkpoint["routed_page_id"] = (
                    routed_page["id"] if routed_page else None
                )
                checkpoint["route_complete"] = True
                save_processed(processed)

                if routed_page:
                    print(f"Routed to: {category}")

            if not reader.mark_email_as_read(email["conversation_id"]):
                print(
                    "Outlook read-state not verified for "
                    f"'{email['subject']}'; leaving for retry"
                )
                continue

            # Attachments are handled only after the read state is verified
            # and at most once per email; the checkpoint prevents duplicate
            # downloads and uploads on any retry cycle.
            if routed_page and not checkpoint.get("attachments_complete"):
                if category in FILE_ATTACHMENT_CATEGORIES:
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

                elif email.get("attachments"):
                    print(
                        "Skipped attachment upload because this routed database "
                        "has no File property."
                    )

                checkpoint["attachments_complete"] = True
                save_processed(processed)

            mark_processed(notion_page["id"])

            processed["completed"].add(fingerprint)
            processed["pending"].pop(fingerprint, None)
            save_processed(processed)
            new_count += 1

            # Telegram notification side effect: the email is finalized above,
            # so a notification failure never reopens or fails processing.
            send_new_email_notification(
                category,
                email["subject"],
                email.get("attachments"),
            )

        except Exception as error:
            print(f"ERROR processing '{email['subject']}': {error}")

    save_processed(processed)

    print(f"New emails processed: {new_count}")


if __name__ == "__main__":
    process_emails()

