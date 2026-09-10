from app.notion.database import create_page


def create_support(name, received=None, seen=False):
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

    if received:
        properties["Received"] = {
            "date": {
                "start": received
            }
        }

    return create_page("supports", properties)
