"""Optional lead-in page shown right before a journey step's feed.

Role: oTree page that softens the jump into the feed with a researcher-written title and
message, configured per step (prefeed_title / prefeed_message). Both blank means no page.
Not in this file: reading and normalizing those step fields (DICE/journey_config.py,
session_config_steps.py).
Key dependencies: otree, DICE.ui_strings.
See also: software/DICE/DICE/C_PreFeed.html, software/DICE/tests/test_prefeed_page.py.

Because oTree treats this app's package __init__.py as both the models and pages module
("noself" apps), C, _step_config, and is_active_round are imported inside each method so
import order relative to __init__.py never matters.
"""
from otree.api import Page

from .ui_strings import get_template_context


def has_prefeed_content(step_config) -> bool:
    """Returns True when a step has a feed and a pre-feed title or message to show before it."""
    step_config = step_config or {}
    if not step_config.get("data_path"):
        return False
    title = str(step_config.get("prefeed_title") or "").strip()
    message = str(step_config.get("prefeed_message") or "").strip()
    return bool(title or message)


class C_PreFeed(Page):
    form_model = "player"

    @staticmethod
    def is_displayed(player):
        from . import C, _step_config, is_active_round

        if not is_active_round(player.session, player.round_number, C.NUM_ROUNDS):
            return False
        return has_prefeed_content(_step_config(player))

    @staticmethod
    def vars_for_template(player):
        from . import _step_config

        step_config = _step_config(player) or {}
        context = get_template_context(player.session.config.get("language", "en"))
        context.update(
            prefeed_title=str(step_config.get("prefeed_title") or "").strip(),
            prefeed_message=str(step_config.get("prefeed_message") or "").strip(),
        )
        return context
