from app.notion.database import create_page


def create_task(name, task_type=None, status=None, priority=None, deadline=None, duration=None):
    properties = {
        "Name": {
            "title": [
                {
                    "text": {
                        "content": name
                    }
                }
            ]
        }
    }

    if task_type:
        properties["Type"] = {
            "select": {
                "name": task_type
            }
        }

    if status:
        properties["Status"] = {
            "status": {
                "name": status
            }
        }

    if priority:
        properties["Priority"] = {
            "select": {
                "name": priority
            }
        }

    if deadline:
        properties["Deadline"] = {
            "date": {
                "start": deadline
            }
        }

    if duration is not None:
        properties["Duration"] = {
            "number": duration
        }

    return create_page("tasks", properties)
