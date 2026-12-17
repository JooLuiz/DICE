"""External-survey bridge page shown after a step whose questionnaire is an external link.

Role: oTree page that opens the step's survey link and records how the participant came back
(automatic callback or manual fallback).
Not in this file: building links and validating callback tokens (DICE/questionnaire_bridge.py).
Key dependencies: otree, DICE.questionnaire_bridge, DICE.player_round_identity, DICE.ui_strings.
See also: software/DICE/DICE/D_Redirect.html.

Because oTree treats this app's package __init__.py as both the models and pages module
("noself" apps), C, _step_config, and is_active_round are imported inside each method so
import order relative to __init__.py never matters.
"""
from otree.api import Page

from .player_round_identity import assign_round_identity
from .questionnaire_bridge import (
    bridge_js_vars,
    build_survey_link,
    callback_is_valid,
    mark_step_completion,
)
from .ui_strings import get_template_context


class D_Redirect(Page):
    form_model = "player"
    form_fields = ["questionnaire_completion_mode", "callback_step_id", "callback_token", "callback_received"]

    @staticmethod
    def is_displayed(player):
        from . import C, _step_config, is_active_round

        if not is_active_round(player.session, player.round_number, C.NUM_ROUNDS):
            return False
        step_config = _step_config(player) or {}
        if step_config.get("questionnaire_mode", "external") != "external":
            return False
        return len(step_config.get("survey_link", "")) > 0

    @staticmethod
    def vars_for_template(player):
        from . import _step_config

        step_config = _step_config(player) or {}
        context = get_template_context(player.session.config.get("language", "en"))
        context.update(
            survey_link=build_survey_link(player=player, step_config=step_config),
            step_id=step_config.get("step_id", ""),
        )
        return context

    @staticmethod
    def js_vars(player):
        from . import _step_config

        step_config = _step_config(player) or {}
        return bridge_js_vars(player=player, step_config=step_config)

    @staticmethod
    def before_next_page(player, timeout_happened):
        from . import _step_config

        step_config = _step_config(player) or {}
        step_id = step_config.get("step_id", "")

        callback_received = player.callback_received == "1"
        callback_valid = False
        completion_mode = player.questionnaire_completion_mode or "manual_fallback"

        if callback_received:
            callback_valid = callback_is_valid(
                player=player,
                expected_step_id=step_id,
                callback_step_id=player.callback_step_id,
                callback_token=player.callback_token,
            )
            if callback_valid:
                completion_mode = "auto_callback"
            elif completion_mode != "manual_fallback":
                completion_mode = "manual_fallback"

        player.callback_valid = callback_valid
        player.questionnaire_completion_mode = completion_mode
        assign_round_identity(player, step_config)
        mark_step_completion(
            player=player,
            step_id=step_id,
            completion_mode=completion_mode,
            callback_valid=callback_valid,
        )
