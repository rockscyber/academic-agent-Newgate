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


def route_email(email, category, info=None):
    received = email.get("date")

    if category in SUPPORT_CATEGORIES:
        return create_support(
            name=email["subject"],
            subject_id=info.get("subject_id") if info else None,
            received=received
        )

    if category in TD_CATEGORIES:
        return create_td(
            name=email["subject"],
            subject_id=info.get("subject_id") if info else None,
            received=received,
            deadline=info.get("deadline") if info else None,
        )

    if category in EXAM_CATEGORIES:
        return create_exam(
            name=email["subject"],
            subject_id=info.get("subject_id") if info else None,
            date=info.get("exam_date") if info else None,
            exam_type=info.get("type") if info else None
        )

    return None
