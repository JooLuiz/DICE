"""Builds the participants table (one row per participant) and steps table (participant x step)."""
from typing import Any, Dict, List

from .parsing import as_flag
from .table import Table

PARTICIPANT_COLUMNS = [
    "participant_code",
    "participant_label",
    "id_in_session",
    "time_started_utc",
    "finished",
    "current_page",
    "device_type",
    "touch_capability",
    "screen_resolution",
    "steps_completed",
    "step_order",
]

STEP_COLUMNS = [
    "participant_code",
    "participant_label",
    "step_id",
    "round_number",
    "channel_type",
    "questionnaire_mode",
    "feed_condition",
    "item_sequence",
    "questionnaire_completion_mode",
    "callback_valid",
    "scroll_sequence_raw",
]


def build_participants_table(participants: List[Dict[str, Any]], players: List[Dict[str, Any]]) -> Table:
    device_by_participant = _first_device_info(players)
    rows = []
    for participant in participants:
        device = device_by_participant.get(participant["code"], {})
        rows.append(
            [
                participant["code"],
                participant["label"],
                participant["id_in_session"],
                participant["time_started_utc"],
                as_flag(participant.get("finished")),
                participant["current_page"],
                device.get("device_type") or "",
                as_flag(device.get("touch_capability")),
                device.get("screen_resolution") or "",
                len(participant.get("completed_steps") or []),
                participant.get("step_order") or "",
            ]
        )
    return Table("participants", list(PARTICIPANT_COLUMNS), rows)


def build_steps_table(players: List[Dict[str, Any]], steps: Dict[str, Dict[str, Any]]) -> Table:
    rows = []
    for player in sorted_players(players):
        step = steps.get(str(player.get("step_id") or ""), {})
        rows.append(
            [
                player["participant_code"],
                player["participant_label"],
                player.get("step_id") or "",
                player["round_number"],
                step.get("channel_type", ""),
                step.get("questionnaire_mode", ""),
                player.get("feed_condition") or "",
                player.get("sequence") or "",
                player.get("questionnaire_completion_mode") or "",
                as_flag(player.get("callback_valid")),
                player.get("scroll_sequence") or "",
            ]
        )
    return Table("steps", list(STEP_COLUMNS), rows)


def _first_device_info(players: List[Dict[str, Any]]) -> Dict[str, Dict[str, Any]]:
    """Device fields are recorded per round; the first round that has them is used."""
    device_by_participant: Dict[str, Dict[str, Any]] = {}
    for player in sorted_players(players):
        if player["participant_code"] in device_by_participant or not player.get("device_type"):
            continue
        device_by_participant[player["participant_code"]] = player
    return device_by_participant


def sorted_players(players: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Orders player rows by participant (id in session), then round."""
    return sorted(
        players,
        key=lambda player: (player.get("participant_id_in_session") or 0, player["participant_code"], player["round_number"]),
    )
