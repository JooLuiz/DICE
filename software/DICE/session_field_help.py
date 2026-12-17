"""Explains the fields on the create-session form.

Role: supplies the short text shown under each create-session label and normalizes the
optional session label submitted with that form.
Not in this file: rendering the form, persisting the session, and the sessions list.
Key dependencies: None.
See also: software/DICE/_templates/otree/includes/CreateSessionForm.html,
software/DICE/tests/test_session_field_help.py.
"""

FIELD_HELP = {
    "session_config": "Chooses the platform, shown as Config in the sessions list and room selector.",
    "num_participants": "How many participant slots this session can assign. For room or study links, set it higher than the number you expect.",
    "label": "Optional name only you see, shown in the sessions list and at the start of each room option.",
    "language": "Chooses English or Portuguese for fixed participant pages, including the Start button.",
    "completion_redirect_url": "Optional link shown as a button on the final debrief page, such as a Prolific completion link.",
    "step_feed_csv_url": "CSV of posts loaded into the participant feed for this step.",
    "step_survey_link": "External questionnaire opened after this step. Leave blank for in-study questions.",
    "step_questionnaire_json": "Questions shown inside the study after this step. Leave blank for an external survey.",
    "step_questionnaire_title": "Heading on the in-study questionnaire. Blank uses the session-language default.",
    "step_prefeed_title": "Optional heading on a page shown just before this step's feed. Leave both pre-feed fields blank to go straight to the feed.",
    "step_prefeed_message": "Optional text on that same page, e.g. what the participant is about to see. HTML is accepted. The button reads Start (Começar in Portuguese).",
    "step_shuffle": "Checked steps swap positions at random with the other checked steps, separately for each participant. Unchecked steps always stay at this position. Check two or more steps, or none.",
    "title": "Researcher's title on the consent form, such as Dr.",
    "full_name": "Researcher's name on the consent form and debrief contact.",
    "eMail": "Contact email on the consent form and debrief page.",
    "study_name": "Participant-facing study name, also shown in the sessions list.",
    "channel_type": "Default feed layout. Each journey step uses this platform.",
    "max_journey_steps": "Maximum number of journey slots this session can contain.",
    "return_param_name": "Link parameter that carries the return address to an external survey. Change only if your survey tool needs another name.",
    "bridge_redirect_delay_ms": "Milliseconds the redirect page waits before opening an external survey.",
    "bridge_redirect_delay_seconds": "Seconds the redirect page waits before opening an external survey.",
    "default_return_strategy": "How a participant returns from an external survey when a step does not override it.",
    "dwell_threshold": "How much of a post must be on screen before its viewing time counts.",
    "story_duration": "Seconds a story stays on screen before it advances.",
    "url_param": "Name of the participant ID added to external survey links. Keep Generic unless your platform needs a specific name (e.g. Prolific).",
    "skip_intro": "Uncheck to skip the consent page.",
    "skip_briefing": "Uncheck to skip the briefing page. It only appears when the briefing text is filled in.",
    "briefing": "Text shown on the briefing page before the first step. Accepts HTML; use Preview to check it.",
    "consent_form": "Custom consent text. Leave blank to use the built-in consent text. Accepts HTML.",
    "survey_link": "Legacy single-step external survey. Journey-step survey links replace it.",
    "data_path": "Legacy single-step feed file. Journey-step CSV links replace it.",
    "delimiter": "Character that separates columns in feed CSV files. Leave empty to detect it automatically.",
    "condition_col": "Optional CSV column that splits posts into experimental conditions. Must match the header exactly.",
    "search_term": "Search text shown in feed layouts that include a search box.",
    "topics": "Shows the topic list in feed layouts that support it.",
    "copy_text": "Extra text shown with call-to-action posts.",
    "show_cta": "Shows call-to-action posts when checked.",
    "cta_text": "Button text on call-to-action posts.",
    "participation_fee": "Payment amount (USD) stored with the session and shown in session properties.",
    "real_world_currency_per_point": "Currency value of one point, used when points are enabled.",
}

FIELD_LABELS = {
    "label": "Internal session name (only you see this)",
    "num_participants": "Number of participants",
    "session_config": "Platform",
    "study_name": "Study name (shown to participants)",
    "title": "Researcher title (e.g. Dr., Prof.)",
    "full_name": "Researcher name",
    "eMail": "Contact email",
    "language": "Participant language",
    "skip_intro": "Show consent page",
    "skip_briefing": "Show briefing page",
    "consent_form": "Custom consent text",
    "briefing": "Briefing text",
    "completion_redirect_url": "Completion link (optional)",
    "delimiter": "CSV column separator",
    "condition_col": "Condition column in CSV",
    "dwell_threshold": "Share of a post that must be visible to count as seen",
    "story_duration": "Seconds each story is shown",
    "search_term": "Search bar text",
    "topics": "Show trending topics sidebar",
    "show_cta": "Show banner ad",
    "cta_text": "Banner button text",
    "copy_text": "Banner text",
    "url_param": "Participant ID source",
    "participation_fee": "Participation fee (USD)",
    "return_param_name": "Return-link parameter name",
    "bridge_redirect_delay_ms": "Delay before opening an external survey (ms)",
    "bridge_redirect_delay_seconds": "Delay before opening an external survey (seconds)",
}

_STEP_HELP_KEYS = {
    "feed_csv_url": "step_feed_csv_url",
    "survey_link": "step_survey_link",
    "questionnaire_json": "step_questionnaire_json",
    "questionnaire_title": "step_questionnaire_title",
    "prefeed_title": "step_prefeed_title",
    "prefeed_message": "step_prefeed_message",
    "shuffle": "step_shuffle",
}


def help_text(field_name: str) -> str:
    """Returns the explanation for one create-session field.

    Args:
        field_name: Config field name, or a fixed form field such as label.

    Returns:
        The explanation shown below that field's label, or an empty string when unknown.
    """
    normalized_name = str(field_name or "")
    if normalized_name in FIELD_HELP:
        return FIELD_HELP[normalized_name]
    if normalized_name.startswith("step_"):
        for suffix, help_key in _STEP_HELP_KEYS.items():
            if normalized_name.endswith("_" + suffix):
                return FIELD_HELP[help_key]
    return ""


help_text.catalog = FIELD_HELP
help_text.labels = FIELD_LABELS


def normalize_session_label(value) -> str:
    """Returns the session label stored from the create-session form.

    Args:
        value: Posted label. A one-item list is accepted from form parsers.

    Returns:
        The stripped label. Blank input stays empty.
    """
    if isinstance(value, (list, tuple)):
        value = value[0] if value else ""
    return str(value or "").strip()
