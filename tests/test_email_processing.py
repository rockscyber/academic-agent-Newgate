import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch


if "notion_client" not in sys.modules:
    notion_client = types.ModuleType("notion_client")

    class Client:
        def __init__(self, *args, **kwargs):
            pass

    notion_client.Client = Client
    sys.modules["notion_client"] = notion_client

if "playwright.sync_api" not in sys.modules:
    playwright = types.ModuleType("playwright")
    sync_api = types.ModuleType("playwright.sync_api")
    sync_api.sync_playwright = None
    playwright.sync_api = sync_api
    sys.modules["playwright"] = playwright
    sys.modules["playwright.sync_api"] = sync_api

from app.ai import classifier
from app.processors import email_processor, router


def subject_page(page_id, name):
    return {
        "id": page_id,
        "properties": {
            "Name": {
                "type": "title",
                "title": [{"plain_text": name}],
            }
        },
    }


class EmailProcessingTests(unittest.TestCase):
    def test_attachment_names_are_sent_to_both_ai_prompts(self):
        response = MagicMock()
        response.raise_for_status.return_value = None
        response.json.return_value = {"response": '{"category": "TD"}'}

        with patch.object(classifier.requests, "post", return_value=response) as post:
            classifier.classify_email("TD", "", ["Ex5 TD3 Solution.pdf"])

        self.assertIn("Ex5 TD3 Solution.pdf", post.call_args.kwargs["json"]["prompt"])

        response.json.return_value = {
            "response": '{"subject": null, "deadline": null, "exam_date": null, "type": null}'
        }
        with patch.object(classifier.requests, "post", return_value=response) as post:
            classifier.extract_email_info("TD", "", "TD", ["Ex5 TD3 Solution.pdf"])

        self.assertIn("Ex5 TD3 Solution.pdf", post.call_args.kwargs["json"]["prompt"])

    def test_subject_resolution_uses_safe_evidence(self):
        subjects = [
            subject_page("os-id", "OS"),
            subject_page("conception-id", "Conception des systemes d information"),
            subject_page("english-id", "English 3"),
        ]

        with patch("app.telegram.tools.list_database", return_value=subjects):
            self.assertEqual(
                email_processor.resolve_subject_id(
                    None,
                    "Vous avez un exam de conception le 31/10/2026",
                ),
                "conception-id",
            )
            self.assertIsNone(
                email_processor.resolve_subject_id(
                    "OS",
                    "Support de cours Elementary English 2",
                )
            )
            self.assertIsNone(
                email_processor.resolve_subject_id(
                    "English 3",
                    "Support de Cours Elementary English 2.docx",
                )
            )

    def test_extracted_dates_are_validated_and_td_deadline_is_routed(self):
        info = email_processor.validate_extracted_dates(
            {
                "deadline": "31/10/2026",
                "exam_date": "31/11/2026",
            }
        )

        self.assertEqual(info["deadline"], "2026-10-31")
        self.assertIsNone(info["exam_date"])

        with patch.object(router, "create_td", return_value={"id": "td"}) as create_td:
            router.route_email(
                {"subject": "TD", "date": "2026-10-01"},
                "TD",
                {"subject_id": "subject", "deadline": "2026-10-31"},
            )

        self.assertEqual(create_td.call_args.kwargs["deadline"], "2026-10-31")

    def test_exam_attachments_are_not_file_routed(self):
        self.assertIn("Support de cours", email_processor.FILE_ATTACHMENT_CATEGORIES)
        self.assertIn("TD", email_processor.FILE_ATTACHMENT_CATEGORIES)
        self.assertNotIn("Examen / contrôle", email_processor.FILE_ATTACHMENT_CATEGORIES)

    def test_pending_checkpoint_prevents_duplicate_page_creation_after_failure(self):
        email = {
            "conversation_id": "conversation-1",
            "sender": "sender",
            "subject": "Support de cours",
            "date": "Thu 9/10/2026 21:01",
            "body": "",
            "attachments": ["support.pdf"],
        }

        with tempfile.TemporaryDirectory() as temp_dir:
            processed_file = Path(temp_dir) / "processed.json"
            reader = MagicMock()
            reader.get_emails.return_value = [email]
            reader.download_email_attachments.side_effect = [RuntimeError("download failed"), []]

            with patch.object(email_processor, "PROCESSED_FILE", processed_file), \
                 patch.object(email_processor, "OutlookReader", return_value=reader), \
                 patch.object(email_processor, "classify_email", return_value="Support de cours"), \
                 patch.object(email_processor, "extract_email_info", return_value={
                     "subject": None,
                     "deadline": None,
                     "exam_date": None,
                     "type": "Course",
                 }), \
                 patch.object(email_processor, "resolve_subject_id", return_value=None), \
                 patch.object(email_processor, "create_email", return_value={"id": "email-id"}) as create_email, \
                 patch.object(email_processor, "route_email", return_value={"id": "support-id"}) as route_email, \
                 patch.object(email_processor, "mark_processed"), \
                 patch.object(email_processor, "send_new_email_notification") as notify:
                email_processor.process_emails()
                email_processor.process_emails()

        create_email.assert_called_once()
        route_email.assert_called_once()
        # The first cycle failed (download error) so nothing was notified;
        # the second cycle finalized the email and notified exactly once.
        notify.assert_called_once_with(
            "Support de cours",
            "Support de cours",
            ["support.pdf"],
        )

    def test_email_not_finalized_when_mark_as_read_fails(self):
        email = {
            "conversation_id": "conversation-1",
            "sender": "sender",
            "subject": "Support de cours",
            "date": "Thu 9/10/2026 21:01",
            "body": "",
            "attachments": ["support.pdf"],
        }

        with tempfile.TemporaryDirectory() as temp_dir:
            processed_file = Path(temp_dir) / "processed.json"
            reader = MagicMock()
            reader.get_emails.return_value = [email]
            reader.download_email_attachments.return_value = []
            reader.mark_email_as_read.side_effect = [False, True]

            with patch.object(email_processor, "PROCESSED_FILE", processed_file), \
                 patch.object(email_processor, "OutlookReader", return_value=reader), \
                 patch.object(email_processor, "classify_email", return_value="Support de cours"), \
                 patch.object(email_processor, "extract_email_info", return_value={
                     "subject": None,
                     "deadline": None,
                     "exam_date": None,
                     "type": "Course",
                 }), \
                 patch.object(email_processor, "resolve_subject_id", return_value=None), \
                 patch.object(email_processor, "create_email", return_value={"id": "email-id"}) as create_email, \
                 patch.object(email_processor, "route_email", return_value={"id": "support-id"}) as route_email, \
                 patch.object(email_processor, "mark_processed") as mark_processed, \
                 patch.object(email_processor, "upload_file"), \
                 patch.object(email_processor, "send_new_email_notification", side_effect=[False, True]) as notify:
                # First cycle: mark-as-read fails -> email must not be finalized.
                email_processor.process_emails()

                saved = __import__("json").loads(
                    processed_file.read_text(encoding="utf-8")
                )
                self.assertNotIn(email_processor.email_fingerprint(email), saved["completed"])
                self.assertIn(email_processor.email_fingerprint(email), saved["pending"])
                mark_processed.assert_not_called()
                create_email.assert_called_once()
                route_email.assert_called_once()
                reader.download_email_attachments.assert_not_called()
                notify.assert_not_called()

                # Second cycle: mark-as-read succeeds -> finalized,
                # and no duplicate Notion records are created.
                email_processor.process_emails()

                saved = __import__("json").loads(
                    processed_file.read_text(encoding="utf-8")
                )
                self.assertIn(email_processor.email_fingerprint(email), saved["completed"])
                self.assertNotIn(email_processor.email_fingerprint(email), saved["pending"])
                create_email.assert_called_once()
                route_email.assert_called_once()
                mark_processed.assert_called_once_with("email-id")
                notify.assert_called_once_with(
                    "Support de cours",
                    "Support de cours",
                    ["support.pdf"],
                )

    def test_notification_sent_once_after_successful_retry(self):
        email = {
            "conversation_id": "conversation-1",
            "sender": "sender",
            "subject": "Analyse 3",
            "date": "Thu 9/10/2026 21:01",
            "body": "",
            "attachments": ["td1.pdf", "td2.pdf"],
        }

        with tempfile.TemporaryDirectory() as temp_dir:
            processed_file = Path(temp_dir) / "processed.json"
            reader = MagicMock()
            reader.get_emails.return_value = [email]
            reader.download_email_attachments.return_value = []
            reader.mark_email_as_read.return_value = True

            with patch.object(email_processor, "PROCESSED_FILE", processed_file), \
                 patch.object(email_processor, "OutlookReader", return_value=reader), \
                 patch.object(email_processor, "classify_email", return_value="TD"), \
                 patch.object(email_processor, "extract_email_info", return_value={
                     "subject": None,
                     "deadline": None,
                     "exam_date": None,
                     "type": "TD",
                 }), \
                 patch.object(email_processor, "resolve_subject_id", return_value=None), \
                 patch.object(email_processor, "create_email", return_value={"id": "email-id"}) as create_email, \
                 patch.object(email_processor, "route_email", side_effect=[
                     RuntimeError("routing failed"),
                     {"id": "td-id"},
                 ]), \
                 patch.object(email_processor, "mark_processed") as mark_processed, \
                 patch.object(email_processor, "upload_file"), \
                 patch.object(email_processor, "send_new_email_notification") as notify:
                # First cycle: routing fails -> not finalized, no notification.
                email_processor.process_emails()

                saved = __import__("json").loads(
                    processed_file.read_text(encoding="utf-8")
                )
                self.assertNotIn(
                    email_processor.email_fingerprint(email),
                    saved["completed"],
                )
                notify.assert_not_called()

                # Second cycle: routing succeeds -> exactly one notification.
                email_processor.process_emails()

        notify.assert_called_once_with("TD", "Analyse 3", ["td1.pdf", "td2.pdf"])
        mark_processed.assert_called_once_with("email-id")
        create_email.assert_called_once()

    def test_telegram_failure_keeps_email_finalized_without_reprocessing(self):
        email = {
            "conversation_id": "conversation-1",
            "sender": "sender",
            "subject": "Analyse 3",
            "date": "Thu 9/10/2026 21:01",
            "body": "",
            "attachments": [],
        }

        with tempfile.TemporaryDirectory() as temp_dir:
            processed_file = Path(temp_dir) / "processed.json"
            reader = MagicMock()
            reader.get_emails.return_value = [email]
            reader.download_email_attachments.return_value = []
            reader.mark_email_as_read.return_value = True

            with patch.object(email_processor, "PROCESSED_FILE", processed_file), \
                 patch.object(email_processor, "OutlookReader", return_value=reader), \
                 patch.object(email_processor, "classify_email", return_value="TD"), \
                 patch.object(email_processor, "extract_email_info", return_value={
                     "subject": None,
                     "deadline": None,
                     "exam_date": None,
                     "type": "TD",
                 }), \
                 patch.object(email_processor, "resolve_subject_id", return_value=None), \
                 patch.object(email_processor, "create_email", return_value={"id": "email-id"}) as create_email, \
                 patch.object(email_processor, "route_email", return_value={"id": "td-id"}), \
                 patch.object(email_processor, "mark_processed") as mark_processed, \
                 patch.object(email_processor, "upload_file"), \
                 patch.object(email_processor, "send_new_email_notification", return_value=False) as notify:
                email_processor.process_emails()

                fingerprint = email_processor.email_fingerprint(email)
                saved = __import__("json").loads(
                    processed_file.read_text(encoding="utf-8")
                )
                self.assertIn(fingerprint, saved["completed"])
                self.assertNotIn(fingerprint, saved["pending"])
                mark_processed.assert_called_once_with("email-id")
                notify.assert_called_once()

                # The notification failed, but the email stays finalized:
                # the retry cycle skips it and does not notify again.
                email_processor.process_emails()

                saved = __import__("json").loads(
                    processed_file.read_text(encoding="utf-8")
                )
                self.assertIn(fingerprint, saved["completed"])
                notify.assert_called_once()
                create_email.assert_called_once()

    def test_retry_does_not_reroute_or_reupload_and_finalizes_once(self):
        email = {
            "conversation_id": "conversation-1",
            "sender": "sender",
            "subject": "Support de cours",
            "date": "Thu 9/10/2026 21:01",
            "body": "",
            "attachments": ["support.pdf"],
        }

        with tempfile.TemporaryDirectory() as temp_dir:
            processed_file = Path(temp_dir) / "processed.json"
            reader = MagicMock()
            reader.get_emails.return_value = [email]
            reader.download_email_attachments.return_value = [
                "data/attachments/support.pdf"
            ]
            reader.mark_email_as_read.side_effect = [False, True, True]

            with patch.object(email_processor, "PROCESSED_FILE", processed_file), \
                 patch.object(email_processor, "OutlookReader", return_value=reader), \
                 patch.object(email_processor, "classify_email", return_value="Support de cours"), \
                 patch.object(email_processor, "extract_email_info", return_value={
                     "subject": None,
                     "deadline": None,
                     "exam_date": None,
                     "type": "Course",
                 }), \
                 patch.object(email_processor, "resolve_subject_id", return_value=None), \
                 patch.object(email_processor, "create_email", return_value={"id": "email-id"}) as create_email, \
                 patch.object(email_processor, "route_email", return_value={"id": "support-id"}) as route_email, \
                 patch.object(email_processor, "upload_file", return_value={"id": "upload-id"}) as upload_file, \
                 patch.object(email_processor, "attach_files_to_page") as attach_files, \
                 patch.object(email_processor, "mark_processed") as mark_processed, \
                 patch.object(email_processor, "send_new_email_notification") as notify:
                fingerprint = email_processor.email_fingerprint(email)

                # Cycle 1: routing succeeds, but read-state verification
                # fails. No attachments may be touched and nothing finalized.
                email_processor.process_emails()

                saved = __import__("json").loads(
                    processed_file.read_text(encoding="utf-8")
                )
                self.assertIn(fingerprint, saved["pending"])
                self.assertTrue(saved["pending"][fingerprint]["route_complete"])
                self.assertFalse(
                    saved["pending"][fingerprint].get("attachments_complete", False)
                )
                self.assertNotIn(fingerprint, saved["completed"])
                self.assertEqual(route_email.call_count, 1)
                self.assertEqual(reader.mark_email_as_read.call_count, 1)
                reader.download_email_attachments.assert_not_called()
                upload_file.assert_not_called()
                attach_files.assert_not_called()
                mark_processed.assert_not_called()
                notify.assert_not_called()

                # Cycle 2: read state verified -> exactly one upload pass,
                # one finalization, one notification.
                email_processor.process_emails()

                saved = __import__("json").loads(
                    processed_file.read_text(encoding="utf-8")
                )
                self.assertIn(fingerprint, saved["completed"])
                self.assertNotIn(fingerprint, saved["pending"])
                self.assertEqual(route_email.call_count, 1)
                self.assertEqual(create_email.call_count, 1)
                self.assertEqual(reader.mark_email_as_read.call_count, 2)
                self.assertEqual(reader.download_email_attachments.call_count, 1)
                upload_file.assert_called_once_with(
                    "data/attachments/support.pdf"
                )
                attach_files.assert_called_once_with(
                    "support-id", ["upload-id"]
                )
                mark_processed.assert_called_once_with("email-id")
                notify.assert_called_once_with(
                    "Support de cours",
                    "Support de cours",
                    ["support.pdf"],
                )

                # Cycle 3: finalized email is skipped entirely.
                email_processor.process_emails()

                self.assertEqual(route_email.call_count, 1)
                self.assertEqual(create_email.call_count, 1)
                self.assertEqual(reader.mark_email_as_read.call_count, 2)
                self.assertEqual(reader.download_email_attachments.call_count, 1)
                upload_file.assert_called_once()
                attach_files.assert_called_once()
                mark_processed.assert_called_once()
                notify.assert_called_once()

    def test_routed_log_printed_only_when_routing_runs(self):
        email = {
            "conversation_id": "conversation-1",
            "sender": "sender",
            "subject": "Support de cours",
            "date": "Thu 9/10/2026 21:01",
            "body": "",
            "attachments": [],
        }

        with tempfile.TemporaryDirectory() as temp_dir:
            processed_file = Path(temp_dir) / "processed.json"
            reader = MagicMock()
            reader.get_emails.return_value = [email]
            reader.mark_email_as_read.side_effect = [False, True]

            with patch.object(email_processor, "PROCESSED_FILE", processed_file), \
                 patch.object(email_processor, "OutlookReader", return_value=reader), \
                 patch.object(email_processor, "classify_email", return_value="Support de cours"), \
                 patch.object(email_processor, "extract_email_info", return_value={
                     "subject": None,
                     "deadline": None,
                     "exam_date": None,
                     "type": "Course",
                 }), \
                 patch.object(email_processor, "resolve_subject_id", return_value=None), \
                 patch.object(email_processor, "create_email", return_value={"id": "email-id"}), \
                 patch.object(email_processor, "route_email", return_value={"id": "support-id"}), \
                 patch.object(email_processor, "mark_processed"), \
                 patch.object(email_processor, "send_new_email_notification"), \
                 patch("builtins.print") as print_mock:
                # Cycle 1: routing runs -> exactly one "Routed to:" log.
                email_processor.process_emails()

                routed_calls = [
                    call
                    for call in print_mock.call_args_list
                    if call.args and call.args[0] == "Routed to: Support de cours"
                ]
                self.assertEqual(len(routed_calls), 1)

                # Cycle 2 (retry): routing skipped -> no new "Routed to:" log.
                email_processor.process_emails()

                routed_calls = [
                    call
                    for call in print_mock.call_args_list
                    if call.args and call.args[0] == "Routed to: Support de cours"
                ]
                self.assertEqual(len(routed_calls), 1)

    def test_processed_state_file_is_anchored_to_project_root(self):
        project_root = Path(email_processor.__file__).resolve().parents[2]

        self.assertEqual(
            email_processor.PROCESSED_FILE,
            project_root / "data" / "processed_emails.json",
        )
        self.assertTrue(email_processor.PROCESSED_FILE.is_absolute())


if __name__ == "__main__":
    unittest.main()
