"""Builds the wide answers table: one row per participant, one column per in-system question.

Single choice -> option label; Likert -> number; open text -> text; multiple choice -> labels
joined by '; ' plus one 0/1 column per option ('{question}__{option_value}').
"""
from typing import Any, Dict, List, Tuple

from .parsing import as_number, load_dict, load_json
from .table import Table

MULTI_SEPARATOR = "; "


def question_columns(steps: List[Dict[str, Any]]) -> List[Tuple[str, Dict[str, Any], Dict[str, Any]]]:
    """Returns (column_name, step, question) per question in step order.

    A question_id reused by another step is prefixed with its step_id so columns stay unique.
    """
    seen: Dict[str, int] = {}
    for step in steps:
        for question in step.get("questionnaire_questions") or []:
            seen[question["question_id"]] = seen.get(question["question_id"], 0) + 1
    columns = []
    for step in steps:
        for question in step.get("questionnaire_questions") or []:
            question_id = question["question_id"]
            name = question_id if seen[question_id] == 1 else f"{step.get('step_id')}__{question_id}"
            columns.append((name, step, question))
    return columns


def option_column(column_name: str, option_value: str) -> str:
    return f"{column_name}__{option_value}"


def build_answers_table(
    participants: List[Dict[str, Any]],
    players: List[Dict[str, Any]],
    responses: List[Dict[str, Any]],
    steps: List[Dict[str, Any]],
) -> Table:
    columns = question_columns(steps)
    header = ["participant_code", "participant_label"]
    for name, _step, question in columns:
        header.append(name)
        if question["question_type"] == "multiple_choice":
            header.extend(option_column(name, option["value"]) for option in question["options"])

    answers = _answers_by_participant(players, responses)
    rows = []
    for participant in participants:
        participant_answers = answers.get(participant["code"], {})
        row: List[Any] = [participant["code"], participant["label"]]
        for _name, step, question in columns:
            key = (str(step.get("step_id")), question["question_id"])
            row.extend(_answer_cells(question, participant_answers.get(key)))
        rows.append(row)
    return Table("answers", header, rows)


def _answers_by_participant(players, responses) -> Dict[str, Dict[Tuple[str, str], Any]]:
    """Stored QuestionnaireResponse rows win; the player's submitted JSON fills any gaps."""
    answers: Dict[str, Dict[Tuple[str, str], Any]] = {}
    for player in players:
        step_id = str(player.get("step_id") or "")
        for question_id, value in load_dict(player.get("questionnaire_answers_json")).items():
            answers.setdefault(player["participant_code"], {})[(step_id, question_id)] = value
    for response in responses:
        value = response["answer_value"]
        if response.get("question_type") == "multiple_choice":
            value = load_json(value, value)
        answers.setdefault(response["participant_code"], {})[(response["step_id"], response["question_id"])] = value
    return answers


def _selected_values(raw: Any) -> List[str]:
    if raw is None or raw == "":
        return []
    if isinstance(raw, list):
        return [str(value) for value in raw]
    parsed = load_json(raw, None)
    if isinstance(parsed, list):
        return [str(value) for value in parsed]
    return [str(raw)]


def _answer_cells(question: Dict[str, Any], raw: Any) -> List[Any]:
    question_type = question["question_type"]
    labels = {option["value"]: option["label"] for option in question.get("options") or []}
    answered = raw is not None and raw != "" and raw != []

    if question_type == "multiple_choice":
        selected = _selected_values(raw)
        joined = MULTI_SEPARATOR.join(labels.get(value, value) for value in selected)
        flags = [(1 if option["value"] in selected else 0) if answered else "" for option in question["options"]]
        return [joined] + flags
    if not answered:
        return [""]
    if question_type == "likert":
        return [as_number(raw)]
    if question_type == "single_choice":
        return [labels.get(str(raw), str(raw))]
    return [str(raw)]
