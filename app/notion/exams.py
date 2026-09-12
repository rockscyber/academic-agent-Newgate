from app.notion.database import create_page


def create_exam(name, subject_id=None, date=None, exam_type=None, notes=None):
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

    if subject_id:
        properties["Subject"] = {
            "relation": [
                {
                    "id": subject_id
                }
            ]
        }

    if date:
        properties["Date"] = {
            "date": {
                "start": date
            }
        }

    if exam_type:
        properties["Type"] = {
            "select": {
                "name": exam_type
            }
        }

    if notes:
        properties["Notes"] = {
            "rich_text": [
                {
                    "text": {
                        "content": notes
                    }
                }
            ]
        }

    return create_page("exams", properties)
