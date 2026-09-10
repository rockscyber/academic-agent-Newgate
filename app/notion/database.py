from app.notion.client import notion
from app.notion.config import DATABASES


def create_page(database, properties):
    return notion.pages.create(
        parent={
            "type": "data_source_id",
            "data_source_id": DATABASES[database]
        },
        properties=properties
    )


def update_page(page_id, properties):
    return notion.pages.update(
        page_id=page_id,
        properties=properties
    )
