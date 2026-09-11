from app.notion.client import notion
from app.notion.config import DATABASES


def list_database(database):
    return notion.data_sources.query(
        data_source_id=DATABASES[database]
    )["results"]


def get_title(page):
    properties = page.get("properties", {})
    for prop in properties.values():
        if prop.get("type") == "title":
            title = prop.get("title", [])
            if title:
                return title[0].get("plain_text", "")
    return ""


def get_supports():
    return [
        {
            "id": page["id"],
            "name": get_title(page),
        }
        for page in list_database("supports")
    ]


def get_tds():
    return [
        {
            "id": page["id"],
            "name": get_title(page),
        }
        for page in list_database("tds")
    ]


def get_tasks():
    return [
        {
            "id": page["id"],
            "name": get_title(page),
        }
        for page in list_database("tasks")
    ]


def get_exams():
    return [
        {
            "id": page["id"],
            "name": get_title(page),
        }
        for page in list_database("exams")
    ]


def get_emails():
    return [
        {
            "id": page["id"],
            "name": get_title(page),
        }
        for page in list_database("emails")
    ]


def update_support_seen(page_id, seen):
    return notion.pages.update(
        page_id=page_id,
        properties={
            "Seen": {
                "checkbox": seen
            }
        }
    )


def update_td(page_id, properties):
    return notion.pages.update(
        page_id=page_id,
        properties=properties
    )


def update_td_status(page_id, status):
    valid_statuses = {
        "not started": "Not started",
        "in progress": "In progress",
        "completed": "Done",
    }

    normalized = valid_statuses.get(status.strip().lower())

    if not normalized:
        raise ValueError(f"Invalid TD status: {status}")

    return update_td(
        page_id,
        {
            "Status": {
                "status": {
                    "name": normalized
                }
            }
        }
    )


def update_td_deadline(page_id, deadline):
    return update_td(
        page_id,
        {
            "Deadline": {
                "date": {
                    "start": deadline
                }
            }
        }
    )


def update_td_seen(page_id, seen):
    return update_td(
        page_id,
        {
            "Seen": {
                "checkbox": seen
            }
        }
    )


def create_td_tool(name, subject_id=None, deadline=None):
    from app.notion.tds import create_td

    return create_td(
        name=name,
        subject_id=subject_id,
        deadline=deadline
    )


def create_task_tool(name, task_type=None, status=None, priority=None, deadline=None, duration=None):
    from app.notion.tasks import create_task

    return create_task(
        name=name,
        task_type=task_type,
        status=status,
        priority=priority,
        deadline=deadline,
        duration=duration
    )


def update_task(page_id, properties):
    return notion.pages.update(
        page_id=page_id,
        properties=properties
    )


def delete_task(page_id):
    return notion.pages.update(
        page_id=page_id,
        archived=True
    )


def create_exam_tool(name, date=None, exam_type=None, notes=None):
    from app.notion.exams import create_exam

    return create_exam(
        name=name,
        date=date,
        exam_type=exam_type,
        notes=notes
    )


def update_exam(page_id, properties):
    return notion.pages.update(
        page_id=page_id,
        properties=properties
    )
