import os

from dotenv import load_dotenv
from playwright.sync_api import sync_playwright

from app.outlook.attachment_reader import AttachmentReader

load_dotenv()


def outlook_headless():
    """Return whether the Outlook browser should run headless.

    Normal Newgate execution is headless. Set OUTLOOK_HEADLESS=false
    (or 0/no) in .env to open a visible browser window for debugging
    or login recovery. Both modes reuse the persistent
    data/browser_profile session; no Outlook logic changes.
    """
    value = os.getenv("OUTLOOK_HEADLESS", "true").strip().lower()
    return value not in ("false", "0", "no")


class OutlookReader:
    attachment_reader = AttachmentReader()

    def __init__(self, profile_path="data/browser_profile"):
        self.profile_path = profile_path

    def download_email_attachments(self, conversation_id):
        """Download attachments from the email identified by conversation_id."""
        with sync_playwright() as p:
            context = p.chromium.launch_persistent_context(
                self.profile_path, headless=outlook_headless()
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

    def mark_email_as_read(self, conversation_id):
        """Mark the email identified by conversation_id as read.

        Uses Outlook's right-click context menu: right-click the unread row,
        then click the exact "Mark as read" action under [role="menu"].
        Returns True only if the email is positively verified as read.
        Returns False if the email is not found, the action is missing,
        or the read state could not be verified.
        """
        try:
            with sync_playwright() as p:
                context = p.chromium.launch_persistent_context(
                    self.profile_path, headless=outlook_headless()
                )
                try:
                    page = context.pages[0] if context.pages else context.new_page()
                    page.goto("https://outlook.office.com/mail/")
                    page.wait_for_timeout(5000)

                    target = self._find_email(page, conversation_id)
                    if target is None:
                        return False

                    state = self._read_state(target)
                    if state == "read":
                        # Positively verified as already read.
                        return True
                    if state != "unread":
                        # The read state cannot be verified: fail safe.
                        return False

                    # Right-click the unread row to open Outlook's context
                    # menu. Never open the email with a normal click.
                    target.click(button="right")
                    page.wait_for_timeout(1000)

                    menu = page.locator('[role="menu"]')
                    if menu.count() == 0:
                        return False

                    mark_action = page.get_by_text("Mark as read", exact=True)
                    if mark_action.count() == 0:
                        return False
                    try:
                        mark_action.first.click()
                    except Exception:
                        return False
                    page.wait_for_timeout(500)

                    verified_target = self._find_email(page, conversation_id)
                    if verified_target is None:
                        return False
                    if self._read_state(verified_target) != "read":
                        # Not positively verified as read: fail safe.
                        return False

                    return True
                finally:
                    context.close()
        except Exception:
            return False

    @staticmethod
    def _find_email(page, conversation_id):
        """Locate the email list item matching conversation_id, or None."""
        email_elements = page.locator('[role="option"][aria-label]')
        for i in range(email_elements.count()):
            email = email_elements.nth(i)
            if email.get_attribute("data-convid") == conversation_id:
                return email
        return None

    @staticmethod
    def _read_state(email):
        """Return "read" or "unread", or None when it cannot be verified.

        A missing or empty aria-label is treated as unverifiable so it can
        never be mistaken for a positively read email.
        """
        label = email.get_attribute("aria-label")
        if not label:
            return None
        if "unread" in label.lower():
            return "unread"
        return "read"

    def get_emails(self):
        """Retrieve a list of emails with metadata."""
        with sync_playwright() as p:
            context = p.chromium.launch_persistent_context(
                self.profile_path, headless=outlook_headless()
            )
            page = context.pages[0] if context.pages else context.new_page()
            page.goto("https://outlook.office.com/mail/")
            page.wait_for_timeout(5000)

            email_elements = page.locator('[role="option"][aria-label]')
            emails = []
            count = email_elements.count()
            for i in range(count):
                email = email_elements.nth(i)
                sender_element = email.locator('span[title*="@"]')
                subject_element = email.locator('span.TtcXM')
                date_element = email.locator('span[title*="/2026"]')
                conversation_id = email.get_attribute("data-convid") or email.get_attribute("id") or ""

                sender = sender_element.inner_text() if sender_element.count() > 0 else ""
                subject = subject_element.inner_text() if subject_element.count() > 0 else ""
                date = date_element.get_attribute("title") if date_element.count() > 0 else ""

                try:
                    email.click()
                    page.wait_for_timeout(1000)
                    body_element = page.locator('[role="document"][aria-label="Message body"]')
                    body = body_element.inner_text() if body_element.count() > 0 else ""
                except Exception:
                    body = ""

                attachments = page.locator('[role="listbox"][aria-label="file attachments"] [role="option"]')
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
