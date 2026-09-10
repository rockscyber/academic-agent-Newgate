from pathlib import Path
from playwright.sync_api import sync_playwright


DOWNLOAD_DIR = Path("data/attachments")


class AttachmentReader:

    def __init__(self, profile_path="data/browser_profile"):
        self.profile_path = profile_path

    def download_current_email_attachments(self, page):
        DOWNLOAD_DIR.mkdir(parents=True, exist_ok=True)

        attachments = page.locator(
            '[role="listbox"][aria-label="file attachments"] '
            '[role="option"]'
        )

        downloaded = []

        for i in range(attachments.count()):
            attachment = attachments.nth(i)

            filename_element = attachment.locator("[title]").first
            filename = filename_element.get_attribute("title")

            if not filename:
                continue

            print(f"Downloading: {filename}")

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
                page.remove_listener("response", handle_response)
                print("Download option not found.")
                continue

            download_option.click()
            page.wait_for_timeout(3000)

            response = response_holder.get("response")

            if response is None:
                page.remove_listener("response", handle_response)
                print("Attachment response not captured.")
                continue

            data = response.body()

            destination = DOWNLOAD_DIR / filename
            destination.write_bytes(data)

            downloaded.append(str(destination))

            print(f"Saved: {destination}")
            print(f"Size: {len(data)} bytes")

            page.remove_listener("response", handle_response)

        return downloaded


if __name__ == "__main__":
    print("Attachment downloader ready!")
