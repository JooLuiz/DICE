"""oTree custom export: one row per feed round plus one row per in-system questionnaire answer.

Role: the rows behind the "custom" export of the DICE app. step_order (last column) is the order
in which the participant saw the steps; every other column is unchanged.
Not in this file: the researcher xlsx/zip export (DICE/research_export/).
Key dependencies: DICE.journey_config, DICE.questionnaire_models, DICE.step_order.

C is imported inside custom_export because this module is imported by DICE/__init__.py.
"""
from .journey_config import is_active_round
from .questionnaire_models import feed_round_export_suffix, questionnaire_response_export_rows
from .step_order import step_order_label


def custom_export(players):
    from . import C

    yield [
        "session",
        "participant_code",
        "participant_label",
        "participant_in_session",
        "condition",
        "item_sequence",
        "scroll_sequence",
        "item_dwell_time_seconds",
        "likes",
        "replies",
        "reposts",
        "promoted_clicks",
        "round_number",
        "step_id",
        "questionnaire_completion_mode",
        "callback_valid",
        "record_type",
        "question_id",
        "question_prompt",
        "question_type",
        "answer_value",
        "step_order",
    ]

    for player in players:
        participant = player.participant
        session = player.session
        if not is_active_round(session, player.round_number, C.NUM_ROUNDS):
            continue

        base_row = [
            session.code,
            participant.code,
            participant.label,
            player.id_in_group,
            player.feed_condition,
            player.sequence,
            player.scroll_sequence,
            player.viewport_data,
            player.likes_data,
            player.replies_data,
            player.reposts_data,
            player.promoted_post_clicks,
            player.round_number,
            player.step_id,
            player.questionnaire_completion_mode,
            player.callback_valid,
        ]
        step_order = [step_order_label(participant)]
        yield base_row + feed_round_export_suffix() + step_order
        for response_row in questionnaire_response_export_rows(player):
            yield base_row + response_row + step_order
