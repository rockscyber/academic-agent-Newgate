import json

from app.processors.classifier import classify_email


def main():
    with open("data/emails.json", "r", encoding="utf-8") as f:
        emails = json.load(f)

    for email in emails:
        category = classify_email(email)

        print(
            f"{category:20} | "
            f"{email['sender']} | "
            f"{email['subject']}"
        )


if __name__ == "__main__":
    main()
