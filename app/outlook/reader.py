from playwright.sync_api import sync_playwright
from app.outlook.attachment_reader import AttachmentReader


class OutlookReader:

    attachment_reader = AttachmentReader()

    def __init__(self, profile_path="data/browser_profile"):
        self.profile_path = profile_path

    def download_email_attachments(self, conversation_id):
        with sync_playwright() as p:
            context = p.chromium.launch_persistent_context(
                self.profile_path,
                headless=False
            )

            page = context.pages[0] if context.pages else context.new_page()
            page.goto("https://outlook.office.com/mail/")
            page.wait_for_timeout(5000)

            email_elements = page.locator('[role="option"][aria-label]')
            target = None

            for i in range(email_elements.count()):
                email = email_elements.nth(i)
                if email.get_attribute("data-convid") == conversation_id:
                    target = email
                    break

            if target is None:
                context.close()
                return []

            target.click()
            page.wait_for_timeout(1000)

            result = self.attachment_reader.download_current_email_attachments(page)
            context.close()
            return result

    def get_emails(self):
        with sync_playwright() as p:
            context = p.chromium.launch_persistent_context(
                self.profile_path,
                headless=False
            )

            page = context.pages[0] if context.pages else context.new_page()

            page.goto("https://outlook.office.com/mail/")
            page.wait_for_timeout(5000)

            email_elements = page.locator(
                '[role="option"][aria-label]'
            )

            emails = []

            count = email_elements.count()
            print(f"Loaded {count} emails.")

            for i in range(count):
                email_elements = page.locator(
                    '[role="option"][aria-label]'
                )

                email = email_elements.nth(i)

                sender_element = email.locator('span[title*="@"]')
                subject_element = email.locator('span.TtcXM')
                date_element = email.locator('span[title*="/2026"]')

                conversation_id = email.get_attribute("data-convid") or email.get_attribute("id") or ""

                sender = (
                    sender_element.inner_text()
                    if sender_element.count() > 0
                    else ""
                )

                subject = (
                    subject_element.inner_text()
                    if subject_element.count() > 0
                    else ""
                )

                date = (
                    date_element.get_attribute("title")
                    if date_element.count() > 0
                    else ""
                )

                try:
                    email.click()
                    page.wait_for_timeout(1000)

                    body_element = page.locator(
                        '[role="document"][aria-label="Message body"]'
                    )

                    body = (
                        body_element.inner_text()
                        if body_element.count() > 0
                        else ""
                    )

                except Exception:
                    body = ""

                attachments = page.locator(
                    '[role="listbox"][aria-label="file attachments"] '
                    '[role="option"]'
                )

                attachment_list = []

                for j in range(attachments.count()):
                    attachment = attachments.nth(j)
                    filename_element = attachment.locator("[title]").first
                    filename = filename_element.get_attribute("title")

                    if filename:
                        attachment_list.append(filename)

                downloaded_attachments = []

                emails.append({
                    "conversation_id": conversation_id,
                    "sender": sender,
                    "subject": subject,
                    "date": date,
                    "body": body,
                    "attachments": attachment_list,
                    "downloaded_attachments": downloaded_attachments
                })

                page.goto("https://outlook.office.com/mail/")
                page.wait_for_timeout(1000)

            context.close()

            return emails
