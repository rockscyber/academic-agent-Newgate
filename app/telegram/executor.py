from app.telegram.tools import (
    get_supports,
    get_tds,
    get_tasks,
    get_exams,
    get_emails,
    update_support_seen,
    create_td_tool,
    create_task_tool,
    create_exam_tool,
    update_task,
    delete_task,
    update_exam,
    create_exam_tool,
    update_td_status,
)


ALLOWED_ACTIONS = {
    "list_supports",
    "list_tds",
    "list_tasks",
    "list_exams",
    "list_emails",
    "update_support",
    "create_td",
    "update_td",
    "create_task",
    "update_task",
    "delete_task",
    "create_exam",
    "update_exam",
}


def execute(action, parameters):
    if action not in ALLOWED_ACTIONS:
        raise ValueError(f"Unsupported action: {action}")

    if action == "list_supports":
        return get_supports()

    if action == "list_tds":
        return get_tds()

    if action == "list_tasks":
        return get_tasks()

    if action == "list_exams":
        return get_exams()

    if action == "list_emails":
        return get_emails()

    if action == "update_support":
        return update_support_seen(
            parameters["page_id"],
            parameters["seen"],
        )

    if action == "create_td":
        return create_td_tool(
            name=parameters["name"],
            subject_id=parameters.get("subject_id"),
            deadline=parameters.get("deadline"),
        )

    if action == "update_td":
        return update_td_status(
            parameters["page_id"],
            parameters["status"],
        )

    if action == "create_task":
        return create_task_tool(
            name=parameters["name"],
            task_type=parameters.get("task_type"),
            status=parameters.get("status"),
            priority=parameters.get("priority"),
            deadline=parameters.get("deadline"),
            duration=parameters.get("duration"),
        )

    if action == "update_exam":
        properties = {}
        if parameters.get("date"):
            properties["Date"] = {"date": {"start": parameters["date"]}}
        if parameters.get("exam_type") or parameters.get("type"):
            properties["Type"] = {"select": {"name": parameters.get("exam_type", parameters.get("type"))}}
        if parameters.get("notes"):
            properties["Notes"] = {"rich_text": [{"text": {"content": parameters["notes"]}}]}
        return update_exam(parameters["page_id"], properties)

    if action == "create_exam":
        return create_exam_tool(
            name=parameters["name"],
            date=parameters.get("date"),
            exam_type=parameters.get("exam_type", parameters.get("type")),
            notes=parameters.get("notes"),
        )

    if action == "delete_task":
        return delete_task(parameters["page_id"])

    if action == "update_task":
        status_map = {"not started": "Not started", "in progress": "In progress", "done": "Done", "completed": "Done"}
        status = status_map.get(parameters.get("status", "").strip().lower())
        if not status:
            raise ValueError("Invalid task status")
        return update_task(
            parameters["page_id"],
            {"Status": {"status": {"name": status}}},
        )
