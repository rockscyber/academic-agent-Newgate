import os
from dotenv import load_dotenv

load_dotenv()

NOTION_TOKEN = os.getenv("NOTION_TOKEN")

DATABASES = {
    "emails": "3d7d3126-a702-800f-97c9-000bdccb0c14",
    "supports": "3d7d3126-a702-807b-a3ab-000b887b895e",
    "tasks": "3d7d3126-a702-80d6-b7e7-000ba2dcd654",
    "exams": "3d7d3126-a702-804a-819e-000bc93966b6",
    "tds": "3d7d3126-a702-809c-a0d9-000b3dc04f9e",
    "subjects": "3d7d3126-a702-80b0-a6f6-000baa8a1bb5",
}
