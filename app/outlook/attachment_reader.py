from pathlib import Path
from playwright.sync_api import sync_playwright


DOWNLOAD_DIR = Path("data/attachments")


class AttachmentReader:

    def __init__(self, profile_path="data/browser_profile"):
        self.profile_path = profile_path

    def get_attachments(self, page):
        attachments = page.locator(
            '[role="listbox"][aria-label="file attachments"] '
            '[role="option"]'
        )

        results = []

        for i in range(attachments.count()):
            attachment = attachments.nth(i)

            filename_element = attachment.locator("[title]").first
            filename = filename_element.get_attribute("title")

            results.append({
                "filename": filename
            })

        return results


if __name__ == "__main__":
    print("Attachment reader ready!")
