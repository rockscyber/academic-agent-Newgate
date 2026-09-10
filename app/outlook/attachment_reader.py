from pathlib import Path
from playwright.sync_api import sync_playwright


DOWNLOAD_DIR = Path("data/attachments")


class AttachmentReader:

    def __init__(self, profile_path="data/browser_profile"):
        self.profile_path = profile_path

    def download_attachments(self, email_index=4):
        DOWNLOAD_DIR.mkdir(parents=True, exist_ok=True)

        with sync_playwright() as p:
            context = p.chromium.launch_persistent_context(
                self.profile_path,
                headless=False
            )

            page = context.pages[0] if context.pages else context.new_page()

            page.goto("https://outlook.office.com/mail/")
            page.wait_for_timeout(5000)

            emails = page.locator('[role="option"][aria-label]')
            print(f"Loaded {emails.count()} emails.")

            emails.nth(email_index).click()
            page.wait_for_timeout(1500)

            attachments = page.locator(
                '[role="listbox"][aria-label="file attachments"] '
                '[role="option"]'
            )

            print(f"Found {attachments.count()} attachment(s).")

            for i in range(attachments.count()):
                attachment = attachments.nth(i)

                filename_element = attachment.locator("[title]").first
                filename = filename_element.get_attribute("title")

                print(f"\nDownloading: {filename}")

                response_holder = {}

                def handle_response(response):
                    if "GetFileAttachment" in response.url:
                        response_holder["response"] = response

                page.on("response", handle_response)

                attachment.click(button="right")
                page.wait_for_timeout(500)

                download_option = page.get_by_text(
                    "Download",
                    exact=True
                )

                if download_option.count() == 0:
                    print("Download option not found.")
                    continue

                download_option.click()

                page.wait_for_timeout(3000)

                response = response_holder.get("response")

                if response is None:
                    print("Attachment response not captured.")
                    continue

                print(f"HTTP status: {response.status}")

                data = response.body()

                destination = DOWNLOAD_DIR / filename
                destination.write_bytes(data)

                print(f"Saved: {destination}")
                print(f"Size: {len(data)} bytes")

                page.remove_listener("response", handle_response)

            context.close()


if __name__ == "__main__":
    reader = AttachmentReader()
    reader.download_attachments()
