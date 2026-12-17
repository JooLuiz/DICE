"""Builds the codebook table and the README text that explain every export column."""
from typing import Any, Dict, List

from .table import Table
from .tables_answers import MULTI_SEPARATOR, option_column, question_columns

CODEBOOK_COLUMNS = [
    "table",
    "column",
    "description",
    "step_id",
    "question_id",
    "question_prompt",
    "question_type",
    "option_value",
    "option_label",
]

FLAG = "1 = yes, 0 = no, empty = not recorded."

COLUMN_DESCRIPTIONS = {
    "participants": {
        "participant_code": "oTree participant code (unique id; joins all tables).",
        "participant_label": "Participant label, e.g. the panel/Prolific id passed in the link.",
        "id_in_session": "Participant number within the session.",
        "time_started_utc": "When the participant opened the first page (UTC).",
        "finished": f"Participant reached the final (debrief) page. {FLAG}",
        "current_page": "Last page the participant reached.",
        "device_type": "Device type detected from screen width (first step).",
        "touch_capability": f"Device supports touch. {FLAG}",
        "screen_resolution": "Screen width x height in pixels.",
        "steps_completed": "Number of journey steps the participant completed.",
        "step_order": "Order in which this participant saw the steps (step ids, first to last).",
    },
    "steps": {
        "participant_code": "oTree participant code.",
        "participant_label": "Participant label.",
        "step_id": "Journey step id (step_1, step_2, ...).",
        "round_number": "oTree round that ran this step.",
        "channel_type": "Feed type shown in this step (Insta, Twitter, ...).",
        "questionnaire_mode": "internal = questionnaire inside DICE, external = survey link.",
        "feed_condition": "Experimental condition the participant was assigned to in this step.",
        "item_sequence": "doc_ids in the order they were shown.",
        "questionnaire_completion_mode": "How the questionnaire step was completed.",
        "callback_valid": f"External survey returned a valid token. {FLAG}",
        "scroll_sequence_raw": "Raw scroll log as recorded (one entry per scroll event, i<doc_id>).",
    },
    "interactions": {
        "participant_code": "oTree participant code.",
        "participant_label": "Participant label.",
        "step_id": "Journey step id.",
        "round_number": "oTree round that ran this step.",
        "feed_condition": "Condition of this participant in this step.",
        "doc_id": "Post id from the feed CSV (see posts table for its content).",
        "position_shown": "Position of the post in the feed (1 = top).",
        "dwell_seconds": "Total seconds the post was visible on screen, summed over all visits.",
        "row_height_px": "Rendered height of the post in pixels.",
        "liked": f"Participant liked the post. {FLAG}",
        "replied": f"Participant replied to the post. {FLAG}",
        "reply_text": "Text of the participant's reply.",
        "reposted": f"Participant reposted the post. {FLAG}",
        "repost_note": "Note the participant added when reposting.",
        "is_promoted": f"Post is sponsored/promoted. {FLAG}",
        "promoted_clicked": f"Participant clicked the promoted post. {FLAG}",
        "first_seen_order": "Order in which the post first appeared in the scroll log, counting posts only "
        "(1 = first; banner and call-to-action events are ignored). Empty for Stories steps, whose log "
        "lists every story rather than the viewed ones.",
        "times_in_scroll_sequence": "How many scroll events were logged while the post was in view. "
        "Empty for Stories steps.",
        "link_clicks": "Times the participant clicked the post's link (Mass Media feeds). Empty for Stories steps.",
    },
    "answers": {
        "participant_code": "oTree participant code.",
        "participant_label": "Participant label.",
    },
}


def build_codebook_table(tables: List[Table], steps: List[Dict[str, Any]]) -> Table:
    rows: List[List[Any]] = []
    for table in tables:
        descriptions = COLUMN_DESCRIPTIONS.get(table.name, {})
        if table.name == "answers":
            rows.extend(_column_row(table.name, column, descriptions[column]) for column in descriptions)
            rows.extend(_question_rows(steps))
        elif table.name == "posts":
            rows.append(
                _column_row(
                    "posts",
                    "(all columns)",
                    "Content of each post as loaded from the feed CSV. Feed order differs per "
                    "participant: see interactions.position_shown.",
                )
            )
        else:
            rows.extend(_column_row(table.name, column, descriptions.get(column, "")) for column in table.header)
    return Table("codebook", list(CODEBOOK_COLUMNS), rows)


def _column_row(table: str, column: str, description: str) -> List[Any]:
    return [table, column, description, "", "", "", "", "", ""]


def _question_rows(steps: List[Dict[str, Any]]) -> List[List[Any]]:
    rows = []
    for name, step, question in question_columns(steps):
        base = [str(step.get("step_id")), question["question_id"], question["prompt"], question["question_type"]]
        rows.append(["answers", name, _question_description(question)] + base + ["", ""])
        for option in question.get("options") or []:
            if question["question_type"] == "multiple_choice":
                column = option_column(name, option["value"])
                description = f"Selected '{option['label']}'. {FLAG}"
                rows.append(["answers", column, description] + base + [option["value"], option["label"]])
            else:
                rows.append(["answers", name, "Answer option"] + base + [option["value"], option["label"]])
    return rows


def _question_description(question: Dict[str, Any]) -> str:
    question_type = question["question_type"]
    if question_type == "multiple_choice":
        return f"Selected option labels, separated by '{MULTI_SEPARATOR}'."
    if question_type == "likert":
        low, high = question.get("likert_min_label") or "", question.get("likert_max_label") or ""
        anchors = f" ({low} ... {high})" if low or high else ""
        return f"Likert value{anchors}."
    if question_type == "single_choice":
        return "Selected option label."
    return "Free-text answer."


def build_readme(session: Dict[str, Any], exported_at_utc: str, tables: List[Table], truncates: bool) -> str:
    counts = {table.name: len(table.rows) for table in tables}
    lines = [
        "DICE research export",
        "",
        f"Study: {session.get('study_name') or '-'}",
        f"Session label: {session.get('label') or '-'}",
        f"Session code: {session.get('code')}",
        f"Exported at (UTC): {exported_at_utc}",
        "",
        "Tables (join them with participant_code):",
        f"- participants: one row per participant ({counts.get('participants', 0)} rows).",
        f"- steps: one row per participant and journey step ({counts.get('steps', 0)} rows).",
        f"- interactions: one row per participant, step and post ({counts.get('interactions', 0)} rows).",
        f"- answers: one row per participant, one column per questionnaire question ({counts.get('answers', 0)} rows).",
        f"- posts: the content of each post shown, per step and condition ({counts.get('posts', 0)} rows).",
        "- codebook: what each column means, plus question wording and answer options.",
        "",
        "Yes/no columns use 1 = yes and 0 = no; empty cells mean the value was not recorded.",
        "In the CSV files, text starting with =, +, - or @ is prefixed with ' so Excel shows it as text.",
    ]
    if truncates:
        lines.append("Excel cells hold at most 32,767 characters; longer values end with '…[truncated]'.")
        lines.append("Use the CSV (zip) export or the raw export for the full values.")
    return "\n".join(lines) + "\n"
