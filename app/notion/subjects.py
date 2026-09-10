from app.notion.database import create_page


def create_subject(name):
    return create_page(
        "subjects",
        {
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
    )
