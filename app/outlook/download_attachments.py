from pathlib import Path
from playwright.sync_api import sync_playwright
import time
import shutil

DOWNLOAD_DIR = Path("data/attachments")
BROWSER_DOWNLOADS = Path.home() / "Downloads"


def main():
    DOWNLOAD_DIR.mkdir(parents=True, exist_ok=True)

    with sync_playwright() as p:
        context = p.chromium.launch_persistent_context(
            "data/browser_profile",
            headless=False
        )

        page = context.pages[0] if context.pages else context.new_page()
        page.goto("https://outlook.office.com/mail/")
        page.wait_for_timeout(5000)

        emails = page.locator('[role="option"][aria-label]')
        emails.nth(4).click()
        page.wait_for_timeout(2000)

        attachment = page.locator(
            '[role="option"][aria-label*="Open"][aria-label*="KB"]'
        ).first

        filename = attachment.locator("[title]").first.get_attribute("title")

        if not filename:
            print("Could not detect attachment filename.")
            context.close()
            return

        print(f"Attachment: {filename}")

        attachment.click(button="right")
        page.wait_for_timeout(1000)

        download_option = page.get_by_text("Download", exact=True)

        if download_option.count() == 0:
            print("Download option not found.")
            context.close()
            return

        download_option.click()

        print("Waiting for download...")
        time.sleep(3)

        source = BROWSER_DOWNLOADS / filename

        if not source.exists():
            print(f"File not found: {source}")
            context.close()
            return

        destination = DOWNLOAD_DIR / filename
        shutil.copy2(source, destination)

        print(f"Saved: {destination}")

        context.close()


if __name__ == "__main__":
    main()
