import os
from dotenv import load_dotenv
from notion_client import Client

load_dotenv()

notion = Client(auth=os.getenv("NOTION_TOKEN"))

response = notion.search()

for item in response["results"]:
    if item["object"] == "data_source":
        data_source = notion.data_sources.retrieve(item["id"])

        print("\nID:", item["id"])
        print("Properties:", list(data_source.get("properties", {}).keys()))
