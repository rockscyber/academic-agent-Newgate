from app.notion.database import create_page, update_page


def create_email(
    name,
    sender=None,
    date=None,
    category=None,
    processed=False,
    attachments=None
):
    properties = {
        "Name": {
            "title": [
                {
                    "text": {
                        "content": name
                    }
                }
            ]
        },
        "Processed": {
            "checkbox": processed
        }
    }

    if sender:
        properties["Sender "] = {
            "rich_text": [
                {
                    "text": {
                        "content": sender
                    }
                }
            ]
        }

    if date:
        properties["Date"] = {
            "date": {
                "start": date
            }
        }

    if category:
        properties["Cat"] = {
            "select": {
                "name": category
            }
        }

    if attachments:
        properties["Attachements"] = {
            "rich_text": [
                {
                    "text": {
                        "content": ", ".join(attachments)
                    }
                }
            ]
        }

    return create_page("emails", properties)


def mark_processed(page_id):
    return update_page(
        page_id,
        {
            "Processed": {
                "checkbox": True
            }
        }
    )
