from playwright.sync_api import sync_playwright


class OutlookReader:

    def __init__(self, profile_path="data/browser_profile"):
        self.profile_path = profile_path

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

                emails.append({
                    "sender": sender,
                    "subject": subject,
                    "date": date,
                    "body": body
                })

                page.goto("https://outlook.office.com/mail/")
                page.wait_for_timeout(1000)

            context.close()

            return emails
