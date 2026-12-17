import json

from otree.api import *

import wide_export_columns  # noqa: F401  installs the wide-CSV step column order on import

from .dynamic_rooms import DynamicRoom  # noqa: F401  registers dynamic room metadata with oTree
from .feed_assignment import clear_feed_cache, prepare_feeds_for_round
from .feed_data import build_feed_template, uses_replies_view
from .journey_config import (
    get_or_create_journey_steps,
    is_active_round,
    is_last_active_round,
)
from .export_custom import custom_export  # noqa: F401  oTree looks up custom_export on this module
from .pages_questionnaire import E_Questionnaire
from .pages_prefeed import C_PreFeed
from .pages_redirect import D_Redirect
from .player_round_identity import assign_round_identity
from .step_order import assign_step_orders, step_config_for_player
from .ui_strings import (
    get_consent_default_template,
    get_debrief_context,
    get_js_strings,
    get_template_context,
)


doc = """
Mimic social media feeds with DICE.
"""


class C(BaseConstants):
    NAME_IN_URL = "DICE"
    PLAYERS_PER_GROUP = None
    NUM_ROUNDS = 6  # matches MAX_CONFIGURABLE_JOURNEY_STEPS (session_config_steps.py), the
                    # form's actual step-slot limit

    RULES_TEMPLATE = "DICE/T_Rules.html"
    CONSENT_TEMPLATE = "DICE/T_Consent.html"
    TOPICS_TEMPLATE = "DICE/T_Trending_Topics.html"
    BANNER_TEMPLATE = "DICE/T_Banner_Ads.html"
    FEED_END_TEMPLATE = "DICE/T_Partial_Feed_End.html"
    FEED_END_STORIES_TEMPLATE = "DICE/T_Partial_Feed_End_Stories.html"
    TWITTER_SIDEBAR_TEMPLATE = "DICE/T_Partial_Twitter_Sidebar.html"

    ITEM_TWITTER = "DICE/T_Item_Twitter.html"
    ITEM_LINKEDIN = "DICE/T_Item_Linkedin.html"
    ITEM_MASS_MEDIA = "DICE/T_Item_Mass_Media.html"
    ITEM_GENERIC = "DICE/T_Item_Generic.html"
    ITEM_INSTA = "DICE/T_Item_Insta.html"
    ITEM_STORIES = "DICE/T_Item_Stories.html"


class Subsession(BaseSubsession):
    feed_conditions = models.StringField(
        doc="all feed conditions of the feeds shown in this round (across steps when steps are shuffled); "
        "each player's own condition is player.feed_condition",
    )
    FEED = models.StringField(
        doc="feed template of this round; exact only when every participant is on the same step "
        "(no shuffled steps). Pages pick the template per player.",
    )


class Group(BaseGroup):
    pass


class Player(BasePlayer):
    feed_condition = models.StringField(doc="indicates the feed condition a player is randomly assigned to")
    sequence = models.StringField(doc="prints the sequence of tweets based on doc_id")
    step_id = models.StringField(doc="configured journey step id", blank=True)
    participant_code_display = models.StringField(
        doc="participant label if set, else oTree code; shown as the row identity on the Data tab.",
        blank=True,
    )

    scroll_sequence = models.LongStringField(doc="tracks the sequence of feed items a participant scrolled through.")
    viewport_data = models.LongStringField(
        doc="JSON list of {doc_id, duration}; duration is how long the item was visible, in decimal seconds.",
    )
    rowheight_data = models.LongStringField(doc="tracks the time feed items were visible in a participants viewport.")
    likes_data = models.LongStringField(doc="tracks likes.", blank=True)
    replies_data = models.LongStringField(doc="tracks replies.", blank=True)
    # New sessions require `otree resetdb` after adding this field.
    reposts_data = models.LongStringField(doc="tracks reposts.", blank=True)
    promoted_post_clicks = models.LongStringField(doc="tracks the clicks on sponsored posts.", blank=True)

    touch_capability = models.BooleanField(
        doc="indicates whether a participant uses a touch device to access survey.",
        blank=True,
    )
    device_type = models.StringField(
        doc="indicates the participant's device type based on screen width.",
        blank=True,
    )
    screen_resolution = models.StringField(
        doc="indicates the participant's screen resolution, i.e., width x height.",
        blank=True,
    )

    questionnaire_completion_mode = models.StringField(doc="auto callback vs manual questionnaire completion", blank=True)
    callback_step_id = models.StringField(doc="callback step id returned by survey platform", blank=True)
    callback_token = models.StringField(doc="callback token returned by survey platform", blank=True)
    callback_received = models.StringField(doc="flag indicating whether callback parameters were returned", blank=True)
    callback_valid = models.BooleanField(doc="callback token validation result", blank=True)

    questionnaire_answers_json = models.LongStringField(
        doc="JSON-encoded answers submitted on the in-system questionnaire page (E_Questionnaire).",
        blank=True,
    )

    feed_items_json = models.LongStringField(
        blank=True,
        doc="JSON-encoded feed items for this round, keyed by display order; replaces the "
        "Participant-level `tweets` field, which incorrectly shared one value across all "
        "rounds of a session (New sessions require `otree resetdb` after adding this field.)",
    )


def _step_config(player: Player):
    """Returns the step this player's participant sees in this round (their own step order)."""
    steps = get_or_create_journey_steps(session=player.session, max_supported_steps=C.NUM_ROUNDS)
    return step_config_for_player(player, steps)


# FUNCTIONS -----
def creating_session(subsession: Subsession):
    session_code = subsession.session.code
    try:
        steps = get_or_create_journey_steps(session=subsession.session, max_supported_steps=C.NUM_ROUNDS)
        players = subsession.get_players()
        if subsession.round_number == 1:
            # oTree calls creating_session round by round after creating every player, so each
            # participant's step order exists before any later round is prepared.
            clear_feed_cache(session_code)
            assign_step_orders(players, steps)
        for player in players:
            assign_round_identity(player, step_config_for_player(player, steps))
        prepare_feeds_for_round(subsession=subsession, steps=steps)
    except BaseException:
        # Creation is aborted: drop this session's cached feeds, they will never be used.
        clear_feed_cache(session_code)
        raise
    if subsession.round_number == C.NUM_ROUNDS:
        # Last creating_session call (oTree runs every round, active or not).
        clear_feed_cache(session_code)


# PAGES
class A_Intro(Page):
    form_model = "player"

    @staticmethod
    def is_displayed(player):
        return (
            player.round_number == 1
            and is_active_round(player.session, player.round_number, C.NUM_ROUNDS)
            and not player.session.config["skip_intro"]
        )

    @staticmethod
    def vars_for_template(player: Player):
        language = player.session.config.get("language", "en")
        context = get_template_context(
            language,
            player.participant.code,
            player.participant.label,
        )
        context["custom_consent_available"] = len(player.session.config["consent_form"]) > 0
        context["consent_default_template"] = get_consent_default_template(language)
        return context


class B_Briefing(Page):
    form_model = "player"

    @staticmethod
    def is_displayed(player):
        return (
            player.round_number == 1
            and is_active_round(player.session, player.round_number, C.NUM_ROUNDS)
            and not player.session.config["skip_briefing"]
            and len(player.session.config["briefing"]) > 0
        )

    @staticmethod
    def vars_for_template(player: Player):
        return get_template_context(player.session.config.get("language", "en"))


class C_Feed(Page):
    form_model = "player"

    @staticmethod
    def is_displayed(player):
        if not is_active_round(player.session, player.round_number, C.NUM_ROUNDS):
            return False
        step_config = _step_config(player) or {}
        return bool(step_config.get("data_path"))

    @staticmethod
    def get_form_fields(player: Player):
        fields = [
            "likes_data",
            "replies_data",
            "reposts_data",
            "promoted_post_clicks",
            "touch_capability",
            "device_type",
            "screen_resolution",
        ]

        step_config = _step_config(player) or {}
        topics = step_config.get("topics", player.session.config["topics"])
        show_cta = step_config.get("show_cta", player.session.config["show_cta"])
        if not (topics and show_cta):
            more_fields = ["scroll_sequence", "viewport_data", "rowheight_data"]
        else:
            more_fields = ["scroll_sequence", "viewport_data", "rowheight_data"]
        return fields + more_fields

    @staticmethod
    def vars_for_template(player: Player):
        label_available = player.participant.label is not None
        step_config = _step_config(player) or {}

        language = player.session.config.get("language", "en")
        context = get_template_context(
            language,
            player.participant.code,
            player.participant.label,
        )
        channel_type = step_config.get("channel_type", player.session.config["channel_type"])
        if channel_type == "Linkedin":
            context["feed_end_seen_text"] = context["ui"]["feed_seen_posts_short"]
        elif channel_type == "Generic":
            context["feed_end_submit_id"] = "submitButton"
        feed_items = json.loads(player.feed_items_json)
        context.update(
            # Per player: participants in the same round may be on different (shuffled) steps.
            feed_template=build_feed_template(
                channel_type=channel_type,
                use_replies_view=uses_replies_view(feed_items),
            ),
            tweets=feed_items,
            topics=step_config.get("topics", player.session.config["topics"]),
            search_term=step_config.get("search_term", player.session.config["search_term"]),
            label_available=label_available,
        )
        return context

    @staticmethod
    def js_vars(player: Player):
        language = player.session.config.get("language", "en")
        return dict(
            dwell_threshold=player.session.config["dwell_threshold"],
            story_duration=player.session.config["story_duration"],
            **get_js_strings(language),
        )

    @staticmethod
    def before_next_page(player, timeout_happened):
        # participant.finished is set on D_Debrief, the end of the study, not after a feed.
        assign_round_identity(player, _step_config(player))


class D_Debrief(Page):
    @staticmethod
    def is_displayed(player):
        return (
            is_active_round(player.session, player.round_number, C.NUM_ROUNDS)
            and is_last_active_round(player.session, player.round_number, C.NUM_ROUNDS)
        )

    @staticmethod
    def vars_for_template(player: Player):
        # D_Debrief is the terminal page of the last active round: reaching it ends the study,
        # whatever mix of feed, external survey and in-system questionnaire the steps use.
        player.participant.finished = True
        return get_debrief_context(player)


page_sequence = [A_Intro, B_Briefing, C_PreFeed, C_Feed, D_Redirect, E_Questionnaire, D_Debrief]
