import os
import unittest
from unittest.mock import patch, MagicMock

from app.outlook.reader import OutlookReader, outlook_headless


class OutlookReadStateFake:
    """Simulates the Outlook DOM state used by mark_email_as_read.

    - get_attribute("data-convid") always returns the conversation id.
    - get_attribute("aria-label") contains "Unread" until the fake
      "Mark as read" context-menu action is clicked.
    - label_mode="missing"/"empty" makes the aria-label None/"" so the
      read state cannot be verified.
    - label_unverifiable_after_click=True removes the aria-label once the
      fake action is clicked (click appears to work, verification cannot).
    - menu_available/action_available control the context menu and the
      exact "Mark as read" action visibility.
    """

    def __init__(
        self,
        unread,
        menu_available=True,
        action_available=True,
        action_click_raises=False,
        label_mode="ok",
        label_unverifiable_after_click=False,
    ):
        self.unread = unread
        self.menu_available = menu_available
        self.action_available = action_available
        self.action_click_raises = action_click_raises
        self.label_mode = label_mode
        self.label_unverifiable_after_click = label_unverifiable_after_click

    def email_element(self, conversation_id="conv1"):
        element = MagicMock()
        element.get_attribute.side_effect = self._get_attribute
        self.conversation_id = conversation_id
        return element

    def _get_attribute(self, attr):
        if attr == "data-convid":
            return self.conversation_id
        mode = self.label_mode
        if self.label_unverifiable_after_click and not self.unread:
            mode = "missing"
        if mode == "missing":
            return None
        if mode == "empty":
            return ""
        return ("Unread message" if self.unread else "Read message")

    def menu(self):
        menu = MagicMock()
        menu.count.return_value = 1 if self.menu_available else 0
        return menu

    def action(self):
        action = MagicMock()
        action.count.return_value = 1 if self.action_available else 0
        if self.action_click_raises:
            action.first.click.side_effect = Exception("click failed")
        else:
            action.first.click.side_effect = self._mark_read
        return action

    def _mark_read(self):
        self.unread = False


class TestOutlookReader(unittest.TestCase):
    def setUp(self):
        self.reader = OutlookReader(profile_path="/tmp/test_profile")

    def _patched_page(self, state):
        mock_sync = patch("app.outlook.reader.sync_playwright").start()
        self.addCleanup(patch.stopall)

        page = MagicMock()
        mock_context = MagicMock()
        mock_sync.return_value.__enter__.return_value.chromium.launch_persistent_context.return_value = mock_context
        mock_context.pages = []
        mock_context.new_page.return_value = page

        email_locator = MagicMock()
        email_locator.count.return_value = 1
        self.email_element = state.email_element()
        email_locator.nth.return_value = self.email_element

        menu = state.menu()

        def locator(selector):
            if selector == '[role="option"][aria-label]':
                return email_locator
            if selector == '[role="menu"]':
                return menu
            return MagicMock()

        page.locator.side_effect = locator
        page.get_by_text.return_value = state.action()
        return page

    def test_mark_email_as_read_target_not_found_returns_false(self):
        state = OutlookReadStateFake(unread=True)
        mock_sync = patch("app.outlook.reader.sync_playwright").start()
        self.addCleanup(patch.stopall)

        page = MagicMock()
        mock_context = MagicMock()
        mock_sync.return_value.__enter__.return_value.chromium.launch_persistent_context.return_value = mock_context
        mock_context.pages = []
        mock_context.new_page.return_value = page

        email_locator = MagicMock()
        email_locator.count.return_value = 1
        email_locator.nth.return_value = MagicMock(
            get_attribute=lambda attr: "different_id"
        )
        page.locator.return_value = email_locator

        self.assertFalse(self.reader.mark_email_as_read("conv1"))

    def test_mark_email_as_read_already_read_returns_true(self):
        state = OutlookReadStateFake(unread=False)
        self._patched_page(state)

        self.assertTrue(self.reader.mark_email_as_read("conv1"))
        self.assertFalse(state.unread)
        # Already read: the row must not be clicked at all.
        self.email_element.click.assert_not_called()

    def test_mark_email_as_read_success_via_context_menu(self):
        state = OutlookReadStateFake(unread=True)
        page = self._patched_page(state)

        self.assertTrue(self.reader.mark_email_as_read("conv1"))
        self.assertFalse(state.unread)
        # The unread row must be right-clicked to open the context menu,
        # never opened with a normal click.
        self.email_element.click.assert_called_once_with(button="right")
        page.get_by_text.assert_called_once_with("Mark as read", exact=True)
        self.assertEqual(page.goto.call_count, 1)

    def test_mark_email_as_read_unread_context_menu_missing_returns_false(self):
        state = OutlookReadStateFake(unread=True, menu_available=False)
        self._patched_page(state)

        self.assertFalse(self.reader.mark_email_as_read("conv1"))
        self.assertTrue(state.unread)
        self.email_element.click.assert_called_once_with(button="right")

    def test_mark_email_as_read_unread_action_missing_returns_false(self):
        state = OutlookReadStateFake(unread=True, action_available=False)
        self._patched_page(state)

        self.assertFalse(self.reader.mark_email_as_read("conv1"))
        self.assertTrue(state.unread)

    def test_mark_email_as_read_action_click_fails_returns_false(self):
        state = OutlookReadStateFake(unread=True, action_click_raises=True)
        self._patched_page(state)

        self.assertFalse(self.reader.mark_email_as_read("conv1"))
        self.assertTrue(state.unread)

    def test_mark_email_as_read_verification_still_unread_returns_false(self):
        # Action click succeeds but the DOM still shows the email as unread.
        state = OutlookReadStateFake(unread=True)
        state.action = lambda: MagicMock(count=lambda: 1, first=MagicMock())
        self._patched_page(state)

        self.assertFalse(self.reader.mark_email_as_read("conv1"))

    def test_mark_email_as_read_missing_label_returns_false(self):
        # A missing aria-label means the read state cannot be verified,
        # so the email must never be treated as read.
        state = OutlookReadStateFake(unread=False, label_mode="missing")
        self._patched_page(state)

        self.assertFalse(self.reader.mark_email_as_read("conv1"))

    def test_mark_email_as_read_empty_label_returns_false(self):
        # An empty aria-label is equally unverifiable and must fail safe.
        state = OutlookReadStateFake(unread=False, label_mode="empty")
        self._patched_page(state)

        self.assertFalse(self.reader.mark_email_as_read("conv1"))

    def test_mark_email_as_read_label_unverifiable_after_click_returns_false(self):
        # The click appears to succeed, but the post-click read state cannot
        # be verified, so success must not be reported.
        state = OutlookReadStateFake(
            unread=True,
            label_unverifiable_after_click=True,
        )
        self._patched_page(state)

        self.assertFalse(self.reader.mark_email_as_read("conv1"))

    @patch("app.outlook.reader.sync_playwright", side_effect=Exception("Playwright error"))
    def test_mark_email_as_read_playwright_exception(self, mock_sync):
        result = self.reader.mark_email_as_read("conv1")
        self.assertFalse(result)

class OutlookHeadlessConfigTests(unittest.TestCase):
    def setUp(self):
        self.reader = OutlookReader(profile_path="/tmp/test_profile")

    @staticmethod
    def _env_without_outlook_headless():
        env = {
            key: value
            for key, value in os.environ.items()
            if key != "OUTLOOK_HEADLESS"
        }
        return patch.dict(os.environ, env, clear=True)

    def test_headless_is_the_default(self):
        with self._env_without_outlook_headless():
            self.assertTrue(outlook_headless())

    def test_unrecognized_values_stay_headless(self):
        for value in ("true", "1", "yes", "", "unexpected"):
            with patch.dict(os.environ, {"OUTLOOK_HEADLESS": value}):
                self.assertTrue(outlook_headless(), value)

    def test_disabled_value_enables_headed_mode(self):
        for value in ("false", "0", "no", "FALSE", "False"):
            with patch.dict(os.environ, {"OUTLOOK_HEADLESS": value}):
                self.assertFalse(outlook_headless(), value)

    def test_launch_uses_the_configured_headless_mode(self):
        mock_sync = patch("app.outlook.reader.sync_playwright").start()
        self.addCleanup(patch.stopall)
        launch = (
            mock_sync.return_value.__enter__.return_value.chromium
            .launch_persistent_context
        )
        launch.return_value = MagicMock()
        launch.return_value.pages = []

        with patch.dict(os.environ, {"OUTLOOK_HEADLESS": "false"}):
            self.reader.mark_email_as_read("conv1")
        launch.assert_called_once_with("/tmp/test_profile", headless=False)

        launch.reset_mock()
        with self._env_without_outlook_headless():
            self.reader.mark_email_as_read("conv1")
        launch.assert_called_once_with("/tmp/test_profile", headless=True)


if __name__ == "__main__":
    unittest.main()
