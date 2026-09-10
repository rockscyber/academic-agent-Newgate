from app.notion.database import create_page


def create_email(name, sender=None, date=None, category=None, processed=False):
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

    return create_page("emails", properties)
