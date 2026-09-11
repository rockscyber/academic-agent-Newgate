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
