from app.notion.supports import create_support
from app.notion.tds import create_td
from app.notion.exams import create_exam


SUPPORT_CATEGORIES = {
    "Support de cours",
}

TD_CATEGORIES = {
    "TD",
    "TP",
}

EXAM_CATEGORIES = {
    "Examen / contrôle",
}


def route_email(email, category):
    received = email.get("date")

    if category in SUPPORT_CATEGORIES:
        return create_support(
            name=email["subject"],
            received=received
        )

    if category in TD_CATEGORIES:
        return create_td(
            name=email["subject"],
            received=received
        )

    if category in EXAM_CATEGORIES:
        return create_exam(
            name=email["subject"]
        )

    return None
