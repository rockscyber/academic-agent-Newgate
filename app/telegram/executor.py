from datetime import datetime
import re

from app.telegram.tools import (
    get_supports,
    get_tds,
    get_tasks,
    get_exams,
    get_emails,
    update_support_seen,
    create_td_tool,
    create_task_tool,
    create_exam_tool,
    update_task,
    delete_task,
    update_exam,
    update_td_status,
)


class DateValidationError(ValueError):
    """Raised when a user-provided date is not a real calendar date."""


EXPLICIT_DATE_PATTERN = re.compile(
    r"(?<!\d)(?:\d{4}-\d{2}-\d{2}|\d{1,2}/\d{1,2}/\d{4})(?!\d)"
)


def normalize_date(value):
    if value is None or value == "":
        return None

    if not isinstance(value, str):
        raise DateValidationError(
            "Invalid date. Please use a real calendar date, for example 31/10/2026."
        )

    value = value.strip()

    for date_format in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(value, date_format).date().isoformat()
        except ValueError:
            pass

    raise DateValidationError(
        "Invalid date. Please use a real calendar date, for example 31/10/2026."
    )


def validate_explicit_dates(message):
    return [
        normalize_date(value)
        for value in EXPLICIT_DATE_PATTERN.findall(message)
    ]


ALLOWED_ACTIONS = {
    "list_supports",
    "get_support",
    "list_tds",
    "get_td",
    "list_tasks",
    "get_task",
    "list_exams",
    "get_exam",
    "list_emails",
    "get_email",
    "update_support",
    "create_td",
    "update_td",
    "create_task",
    "update_task",
    "delete_task",
    "create_exam",
    "update_exam",
}


def find_item(items, page_id):
    for item in items:
        if item["id"] == page_id:
            return item

    raise ValueError(f"Item not found: {page_id}")


def execute(action, parameters):
    if action not in ALLOWED_ACTIONS:
        raise ValueError(f"Unsupported action: {action}")

    if action == "list_supports":
        return get_supports()

    if action == "get_support":
        return find_item(
            get_supports(),
            parameters["page_id"],
        )

    if action == "list_tds":
        return get_tds()

    if action == "get_td":
        return find_item(
            get_tds(),
            parameters["page_id"],
        )

    if action == "list_tasks":
        return get_tasks()

    if action == "get_task":
        return find_item(
            get_tasks(),
            parameters["page_id"],
        )

    if action == "list_exams":
        return get_exams()

    if action == "get_exam":
        return find_item(
            get_exams(),
            parameters["page_id"],
        )

    if action == "list_emails":
        return get_emails()

    if action == "get_email":
        return find_item(
            get_emails(),
            parameters["page_id"],
        )

    if action == "update_support":
        return update_support_seen(
            parameters["page_id"],
            parameters["seen"],
        )

    if action == "create_td":
        return create_td_tool(
            name=parameters["name"],
            subject_id=parameters.get("subject_id"),
            deadline=normalize_date(parameters.get("deadline")),
        )

    if action == "update_td":
        return update_td_status(
            parameters["page_id"],
            parameters["status"],
        )

    if action == "create_task":
        return create_task_tool(
            name=parameters["name"],
            task_type=parameters.get("task_type"),
            status=parameters.get("status"),
            priority=parameters.get("priority"),
            deadline=normalize_date(parameters.get("deadline")),
            duration=parameters.get("duration"),
        )

    if action == "update_exam":
        properties = {}

        if parameters.get("date"):
            properties["Date"] = {
                "date": {
                    "start": normalize_date(parameters["date"])
                }
            }

        if parameters.get("exam_type") or parameters.get("type"):
            properties["Type"] = {
                "select": {
                    "name": parameters.get(
                        "exam_type",
                        parameters.get("type")
                    )
                }
            }

        if parameters.get("notes"):
            properties["Notes"] = {
                "rich_text": [
                    {
                        "text": {
                            "content": parameters["notes"]
                        }
                    }
                ]
            }

        return update_exam(
            parameters["page_id"],
            properties,
        )

    if action == "create_exam":
        exam_date = parameters.get("date", parameters.get("Date"))

        return create_exam_tool(
            name=parameters["name"],
            subject_id=parameters.get("subject_id"),
            date=normalize_date(exam_date),
            exam_type=parameters.get(
                "exam_type",
                parameters.get("type")
            ),
            notes=parameters.get("notes"),
        )

    if action == "delete_task":
        return delete_task(
            parameters["page_id"]
        )

    if action == "update_task":
        status_map = {
            "not started": "Not started",
            "in progress": "In progress",
            "done": "Done",
            "completed": "Done",
        }

        status = status_map.get(
            parameters.get("status", "").strip().lower()
        )

        if not status:
            raise ValueError("Invalid task status")

        return update_task(
            parameters["page_id"],
            {
                "Status": {
                    "status": {
                        "name": status
                    }
                }
            },
        )
