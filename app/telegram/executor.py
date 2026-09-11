from app.telegram.tools import (
    get_supports,
    update_support_seen,
)


ALLOWED_ACTIONS = {
    "list_supports",
    "update_support",
}


def execute(action, parameters):
    if action not in ALLOWED_ACTIONS:
        return None

    if action == "list_supports":
        return get_supports()

    if action == "update_support":
        return update_support_seen(
            parameters["page_id"],
            parameters["seen"],
        )
