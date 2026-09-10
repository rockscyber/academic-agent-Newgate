import json
from app.outlook.reader import OutlookReader


def main():
    reader = OutlookReader()
    emails = reader.get_emails()

    with open("data/emails.json", "w", encoding="utf-8") as f:
        json.dump(emails, f, ensure_ascii=False, indent=2)

    print(f"Saved {len(emails)} emails to data/emails.json")


if __name__ == "__main__":
    main()
