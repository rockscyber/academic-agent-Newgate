from app.notion.database import create_page


def create_support(name, subject_id=None, received=None, seen=False):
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
        "Seen": {
            "checkbox": seen
        }
    }

    if subject_id:
        properties["Subject"] = {
            "relation": [
                {
                    "id": subject_id
                }
            ]
        }

    if received:
        properties["Received"] = {
            "date": {
                "start": received
            }
        }

    return create_page("supports", properties)
