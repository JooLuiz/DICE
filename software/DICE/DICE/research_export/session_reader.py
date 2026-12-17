"""Loads one session's export data from the database into plain dicts.

Role: the only research-export module that touches oTree models; table builders take its output.
Not in this file: shaping rows (tables_*.py) or writing files (writers.py).
Key dependencies: DICE.Player, DICE.questionnaire_models.QuestionnaireResponse, DICE.journey_config.
"""
from typing import Any, Dict

PLAYER_FIELDS = (
    "step_id",
    "feed_condition",
    "sequence",
    "scroll_sequence",
    "viewport_data",
    "rowheight_data",
    "likes_data",
    "replies_data",
    "reposts_data",
    "promoted_post_clicks",
    "feed_items_json",
    "questionnaire_answers_json",
    "device_type",
    "touch_capability",
    "screen_resolution",
    "questionnaire_completion_mode",
    "callback_valid",
)


def load_session_data(session_code: str) -> Dict[str, Any]:
    """Returns {'session': ..., 'steps': [...], 'participants': [...], 'players': [...], 'responses': [...]}."""
    # Imported lazily so table modules don't depend on the database at import time.
    from otree.models import Session

    from DICE import C, Player
    from DICE.journey_config import get_or_create_journey_steps
    from DICE.questionnaire_models import QuestionnaireResponse

    session = Session.objects_get(code=session_code)
    steps = get_or_create_journey_steps(session=session, max_supported_steps=C.NUM_ROUNDS)
    active_rounds = len(steps)

    participants = sorted(session.get_participants(), key=lambda participant: participant.id_in_session)
    players = Player.objects_filter(session=session).order_by(Player.round_number).all()
    responses = (
        QuestionnaireResponse.objects_filter(session_code=session.code).order_by(QuestionnaireResponse.id).all()
    )

    return {
        "session": _session_dict(session),
        "steps": [dict(step) for step in steps],
        "participants": [_participant_dict(participant) for participant in participants],
        "players": [_player_dict(player) for player in players if player.round_number <= active_rounds],
        "responses": [_response_dict(response) for response in responses],
    }


def load_session_summary(session_code: str) -> Dict[str, Any]:
    """Returns only {'code', 'label', 'study_name'}; used to name the raw wide CSV."""
    from otree.models import Session

    return _session_dict(Session.objects_get(code=session_code))


def _session_dict(session) -> Dict[str, Any]:
    return {
        "code": session.code,
        "label": session.label or "",
        "study_name": str(session.config.get("study_name") or ""),
    }


def _participant_dict(participant) -> Dict[str, Any]:
    participant_vars = participant.vars or {}
    return {
        "code": participant.code,
        "label": participant.label or "",
        "id_in_session": participant.id_in_session,
        "time_started_utc": participant.time_started_utc or "",
        "finished": participant_vars.get("finished", ""),
        "current_page": participant._current_page_name or "",
        "completed_steps": list((participant_vars.get("journey_completed_steps") or {}).keys()),
        "step_order": str(participant_vars.get("journey_step_order") or ""),
    }


def _player_dict(player) -> Dict[str, Any]:
    row: Dict[str, Any] = {
        "participant_code": player.participant.code,
        "participant_label": player.participant.label or "",
        "participant_id_in_session": player.participant.id_in_session,
        "round_number": player.round_number,
    }
    for field_name in PLAYER_FIELDS:
        row[field_name] = player.field_maybe_none(field_name)
    return row


def _response_dict(response) -> Dict[str, Any]:
    return {
        "participant_code": response.participant_code,
        "step_id": response.step_id,
        "question_id": response.question_id,
        "question_type": response.question_type,
        "answer_value": response.answer_value or "",
    }
