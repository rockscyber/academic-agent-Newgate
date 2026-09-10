from playwright.sync_api import sync_playwright


class AttachmentReader:

    def __init__(self, profile_path="data/browser_profile"):
        self.profile_path = profile_path

    def get_attachments(self, email_index=4):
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

            results = []

            for i in range(attachments.count()):
                attachment = attachments.nth(i)

                filename_element = attachment.locator("[title]").first

                filename = (
                    filename_element.get_attribute("title")
                    if filename_element.count() > 0
                    else ""
                )

                aria = attachment.get_attribute("aria-label")

                results.append({
                    "filename": filename,
                    "aria_label": aria
                })

            context.close()

            return results


if __name__ == "__main__":
    reader = AttachmentReader()
    attachments = reader.get_attachments()

    print("\nAttachments found:")

    for attachment in attachments:
        print(attachment)
