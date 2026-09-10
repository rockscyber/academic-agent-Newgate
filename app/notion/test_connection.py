import os
from dotenv import load_dotenv
from notion_client import Client

load_dotenv()

notion = Client(auth=os.getenv("NOTION_TOKEN"))

response = notion.search()

print("Notion connection successful!")
print(f"Found {len(response['results'])} accessible pages/databases.")
