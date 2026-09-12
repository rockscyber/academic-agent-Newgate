import unittest
from unittest.mock import patch
import sys
import types


if "notion_client" not in sys.modules:
    notion_client = types.ModuleType("notion_client")

    class Client:
        def __init__(self, *args, **kwargs):
            pass

    notion_client.Client = Client
    sys.modules["notion_client"] = notion_client

from app.telegram import agent, executor, memory


TD_ID = "11111111111111111111111111111111"
SUBJECT_ID = "22222222222222222222222222222222"


def subject_page(subject_id=SUBJECT_ID, name="Conception"):
    return {
        "id": subject_id,
        "properties": {
            "Name": {
                "type": "title",
                "title": [{"plain_text": name}],
            }
        },
    }


class TelegramHardeningTests(unittest.TestCase):
    def setUp(self):
        memory.conversation_history.clear()
        memory.conversation_state.clear()

    def test_td_details_are_complete_and_hide_ids(self):
        td = {
            "id": TD_ID,
            "name": "NEWGATE TEST TD",
            "Status": "In progress",
            "Seen": False,
            "Received": None,
            "Deadline": "2026-10-31",
            "Subject": [SUBJECT_ID],
            "File": ["Ex5 TD3 Solution.pdf"],
        }

        with patch.object(agent, "detect_context", return_value={"tds": [td]}), \
             patch.object(agent, "decide", return_value={
                 "action": "get_td",
                 "parameters": {"page_id": TD_ID},
                 "response": f"ID {TD_ID}",
             }), \
             patch.object(agent, "list_database", return_value=[subject_page()]), \
             patch("app.telegram.executor.execute", return_value=td):
            response = agent.handle_message(
                "give me all available information about NEWGATE TEST TD",
                "details-user",
            )

        self.assertIn("Status: In progress", response)
        self.assertIn("Seen: No", response)
        self.assertIn("Deadline: 2026-10-31", response)
        self.assertIn("Subject: Conception", response)
        self.assertIn("File: Ex5 TD3 Solution.pdf", response)
        self.assertNotIn(TD_ID, response)
        self.assertNotIn(SUBJECT_ID, response)

    def test_unique_support_details_bypass_llm_and_show_file_name(self):
        support_id = "33333333333333333333333333333333"
        support = {
            "id": support_id,
            "name": "Support de cours - Analyse 3",
            "Seen": False,
            "Subject": [SUBJECT_ID],
            "File": ["Support_de_Cours.pdf"],
        }

        with patch.object(
            agent,
            "detect_context",
            return_value={"supports": [support]},
        ), patch.object(agent, "decide") as decide, \
             patch.object(agent, "list_database", return_value=[subject_page()]), \
             patch("app.telegram.executor.execute", return_value=support) as execute:
            response = agent.handle_message(
                "give me all available information about Support de cours - Analyse 3",
                "unique-support-user",
            )

        decide.assert_not_called()
        execute.assert_called_once_with("get_support", {"page_id": support_id})
        self.assertIn("File: Support_de_Cours.pdf", response)
        self.assertNotIn(support_id, response)

    def test_support_details_ignore_same_titled_email_candidates_from_history(self):
        support_id = "33333333333333333333333333333333"
        support = {
            "id": support_id,
            "name": "Support de cours - Analyse 3",
            "Subject": [SUBJECT_ID],
            "File": ["Support_de_Cours.pdf"],
        }
        emails = [
            {
                "id": f"{number:032x}",
                "name": "Support de cours - Analyse 3",
                "Attachements": [],
            }
            for number in (10, 11, 12)
        ]

        with patch.object(
            agent,
            "detect_context",
            return_value={"supports": [support], "emails": emails},
        ), patch.object(agent, "decide") as decide, \
             patch.object(agent, "list_database", return_value=[subject_page()]), \
             patch("app.telegram.executor.execute", return_value=support) as execute:
            response = agent.handle_message(
                "give me all available information about Support de cours - Analyse 3",
                "support-history-user",
            )

        decide.assert_not_called()
        execute.assert_called_once_with("get_support", {"page_id": support_id})
        self.assertIn("File: Support_de_Cours.pdf", response)
        self.assertNotIn("Attachements", response)

    def test_email_duplicates_still_allow_any_one_you_want(self):
        first_id = "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
        second_id = "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"
        duplicate_emails = [
            {"id": second_id, "name": "Support de cours - Analyse 3"},
            {"id": first_id, "name": "Support de cours - Analyse 3"},
        ]
        selected = {
            "id": first_id,
            "name": "Support de cours - Analyse 3",
            "Processed": True,
        }

        with patch.object(
            agent,
            "detect_context",
            return_value={"emails": duplicate_emails},
        ), patch.object(agent, "list_database", return_value=[subject_page()]), \
             patch("app.telegram.executor.execute", return_value=selected) as execute:
            first_response = agent.handle_message(
                "give me all available information about email Support de cours - Analyse 3",
                "email-ambiguity-user",
            )
            second_response = agent.handle_message(
                "any one you want",
                "email-ambiguity-user",
            )

        self.assertIn("multiple items", first_response)
        execute.assert_called_once_with("get_email", {"page_id": first_id})
        self.assertIn("Processed: Yes", second_response)

    def test_any_one_selects_the_deterministic_pending_match(self):
        first_id = "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
        second_id = "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"
        duplicate_supports = [
            {"id": second_id, "name": "Support de cours - Analyse 3"},
            {"id": first_id, "name": "Support de cours - Analyse 3"},
        ]
        selected = {
            "id": first_id,
            "name": "Support de cours - Analyse 3",
            "Seen": False,
            "Subject": [SUBJECT_ID],
        }

        with patch.object(
            agent,
            "detect_context",
            return_value={"supports": duplicate_supports},
        ), patch.object(agent, "list_database", return_value=[subject_page()]), \
             patch("app.telegram.executor.execute", return_value=selected) as execute:
            first_response = agent.handle_message(
                "give me all available information about Support de cours - Analyse 3",
                "ambiguity-user",
            )
            second_response = agent.handle_message("any one you want", "ambiguity-user")

        self.assertIn("multiple items", first_response)
        execute.assert_called_once_with(
            "get_support",
            {"page_id": first_id},
        )
        self.assertIn("Details for Support de cours - Analyse 3", second_response)

    def test_where_follow_up_reuses_the_last_selected_item(self):
        td = {
            "id": TD_ID,
            "name": "NEWGATE TEST TD",
            "Status": "In progress",
            "Subject": [SUBJECT_ID],
        }

        with patch.object(agent, "detect_context", return_value={"tds": [td]}), \
             patch.object(agent, "decide", return_value={
                 "action": "get_td",
                 "parameters": {"page_id": TD_ID},
                 "response": "Short answer",
             }) as decide, \
             patch.object(agent, "list_database", return_value=[subject_page()]), \
             patch("app.telegram.executor.execute", return_value=td) as execute:
            agent.handle_message("details for NEWGATE TEST TD", "follow-up-user")
            response = agent.handle_message("where?", "follow-up-user")

        self.assertEqual(decide.call_count, 0)
        self.assertEqual(execute.call_count, 2)
        self.assertIn("Details for NEWGATE TEST TD", response)
        self.assertIn("Subject: Conception", response)

    def test_invalid_dates_are_rejected(self):
        for value in ("31/11/2026", "31/02/2027"):
            with self.assertRaises(executor.DateValidationError):
                executor.normalize_date(value)

    def test_valid_date_is_normalized_before_td_creation(self):
        with patch.object(executor, "create_td_tool", return_value={"ok": True}) as create_td:
            executor.execute(
                "create_td",
                {"name": "TD 1", "deadline": "31/10/2026"},
            )

        self.assertEqual(create_td.call_args.kwargs["deadline"], "2026-10-31")

    def test_exam_date_update_is_normalized(self):
        with patch.object(executor, "update_exam", return_value={"ok": True}) as update_exam:
            executor.execute(
                "update_exam",
                {"page_id": "exam", "date": "31/10/2026"},
            )

        self.assertEqual(
            update_exam.call_args.args[1]["Date"]["date"]["start"],
            "2026-10-31",
        )

    def test_invalid_explicit_exam_date_is_rejected_before_ollama(self):
        with patch.object(agent, "detect_context", return_value={"exams": []}), \
             patch.object(agent, "decide") as decide, \
             patch.object(executor, "create_exam_tool") as create_exam:
            response = agent.handle_message("create an exam on 31/11/2026", "date-user")

        decide.assert_not_called()
        self.assertEqual(
            response,
            "Invalid date. Please use a real calendar date, for example 31/10/2026.",
        )
        create_exam.assert_not_called()

    def test_valid_explicit_exam_date_is_injected_when_llm_omits_it(self):
        with patch.object(agent, "detect_context", return_value={"exams": []}), \
             patch.object(agent, "decide", return_value={
                 "action": "create_exam",
                 "parameters": {"name": "OS Exam"},
                 "response": "Exam for OS created.",
             }), \
             patch.object(executor, "create_exam_tool", return_value={"ok": True}) as create_exam:
            response = agent.handle_message(
                "create an exam for OS on 31/10/2026",
                "injected-date-user",
            )

        self.assertEqual(response, "Exam for OS created.")
        self.assertEqual(create_exam.call_args.kwargs["date"], "2026-10-31")

    def test_existing_task_td_exam_and_support_dispatches_remain_available(self):
        with patch.object(executor, "update_support_seen", return_value={"ok": True}) as update_support, \
             patch.object(executor, "update_td_status", return_value={"ok": True}) as update_td, \
             patch.object(executor, "create_task_tool", return_value={"ok": True}) as create_task, \
             patch.object(executor, "create_exam_tool", return_value={"ok": True}) as create_exam:
            executor.execute(
                "update_support",
                {"page_id": "support", "seen": True},
            )
            executor.execute(
                "update_td",
                {"page_id": "td", "status": "done"},
            )
            executor.execute(
                "create_task",
                {"name": "Task 1", "deadline": "31/10/2026"},
            )
            executor.execute(
                "create_exam",
                {"name": "Exam 1", "date": "31/10/2026"},
            )

        update_support.assert_called_once_with("support", True)
        update_td.assert_called_once_with("td", "done")
        self.assertEqual(create_task.call_args.kwargs["deadline"], "2026-10-31")
        self.assertEqual(create_exam.call_args.kwargs["date"], "2026-10-31")


if __name__ == "__main__":
    unittest.main()
