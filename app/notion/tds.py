from app.notion.database import create_page


def create_td(name, received=None, seen=False, deadline=None):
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
        },
        "Status": {
            "status": {
                "name": "Not started"
            }
        }
    }

    if received:
        properties["Received"] = {
            "date": {
                "start": received
            }
        }

    if deadline:
        properties["Deadline"] = {
            "date": {
                "start": deadline
            }
        }

    return create_page("tds", properties)
