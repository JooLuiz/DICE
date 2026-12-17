
![DICE vs. Twitter Interface](misc/img/oFeeds-screenshots_2.png?raw=true "DICE compared to Twitter")


# 🎲 Digital In-Context Experiments (DICE)

DICE (formerly called _oFeeds_) offers an assortment of oTree ([Chen, Schonger, and Wickens 2016](https://doi.org/doi.org/10.1016/j.jbef.2015.12.001)) applications designed to simulate news, shopping, and social media feeds. 
This suite of tools is tailored for marketing researchers, enabling them to develop more realistic stimuli for their studies.

A key feature of DICE is its user-friendly design, which allows researchers to effortlessly manipulate a feed without any coding requirement. 
Functioning similarly to content management systems, DICE is structured so that alterations to a single `*.csv` file are sufficient to modify the content and appearance of the feed. 
This streamlined process facilitates quick and efficient changes, enhancing the flexibility and ease of use.

As of today, this page focuses on DICE's capabilities for mimicking social media feeds. 
It provides guidance on how to utilize the tool for creating and customizing dynamic, interactive social media environments for research purposes.

## Features

- Stable and Fully Randomized Group Assignment: Each participant in a study is assigned to an experimental condition through a randomization process. This contrasts with the non-randomized approaches often found in observational and platform studies.
- Exposure to Rich, Interactive Context: Unlike static vignette studies, participants engage with a dynamic and immersive environment. Additionally, unlike observational and platform studies, researchers maintain full control over the context of the study.
- Advanced Metrics for Researchers: DICE provides novel metrics, including latent measures like per-item dwell time. `viewport_data` (and the custom-export column `item_dwell_time_seconds`) stores each item's visible time as decimal seconds in `{doc_id, duration}` objects. These metrics can be integrated with direct responses such as likes or comments, and supplemented with post-experiment survey data, offering a more comprehensive analysis than traditional vignette, observational, and platform studies.
- Facilitation of Replicability: The researcher exercises complete control over the content and its delivery, ensuring thorough documentation. This feature simplifies the process of replicating stimuli presented in the study, a notable advantage over platform studies where such control and documentation may be limited.

## Usage

![Screenshot of oCom App](misc/img/figure-4.png?raw=true "Configuration Process")

1. Create and upload a `*.csv` containing all the content you want to display as well as information about potential experimental conditions. You can download a template [here](https://feed-config-2053f6176aba.herokuapp.com/static/sample_feed.csv).
2. If desired, create a post-experiment survey (e.g. in Qualtrics) with embedded data (to accept user IDs and completion codes as URL parameters).
2. Visit the **[DICE App](https://www.dice-app.org/)** and provide the required information (such as a [raw](https://docs.github.com/enterprise-cloud@latest/repositories/working-with-files/using-files/viewing-a-file#:~:text=With%20the%20raw%20view%2C%20you,the%20file%20view%2C%20click%20Raw.) link to the `*.csv` file you uploaded and the Qualtrics survey).
3. The DICE App provides URLs for the researcher to monitor the study and to distribute to prospective participants (e.g. via Prolific).

As the tool is under development, please [contact me](mailto:hauke.roggenkamp@unisg.ch) prior to running a study.

## Multi-Step Feed + Questionnaire Journeys

DICE can now be configured as a repeated sequence of feed exposure and questionnaire steps:
`feed_1 -> questionnaire_1 -> feed_2 -> questionnaire_2 -> ...`

In `settings.py`, use `journey_steps` to define each cycle:

```python
SESSION_CONFIG_DEFAULTS = dict(
    ...
    max_journey_steps=20,
    return_param_name="return_url",
    journey_steps=[
        dict(
            step_id="step_1",
            channel_type="Twitter",
            data_path="https://raw.githubusercontent.com/.../step_1.csv",
            delimiter="",  # empty = auto-detect; or set ",", ";", "\t"
            condition_col="condition",
            survey_link="https://your-platform.example/form-1",
            url_param="PROLIFIC_PID",  # per-step override; the default is "participant_id"
            return_strategy="auto_or_manual",
        ),
        dict(
            step_id="step_2",
            channel_type="Insta",
            data_path="https://raw.githubusercontent.com/.../step_2.csv",
            delimiter="",  # empty = auto-detect; or set ",", ";", "\t"
            condition_col="condition",
            survey_link="https://your-platform.example/form-2",
            url_param="PROLIFIC_PID",
            return_strategy="auto_or_manual",
        ),
    ],
)
```

Notes:
- If `journey_steps` is empty, DICE falls back to the previous single-step behavior from legacy keys (`channel_type`, `data_path`, `survey_link`, etc.).
- Every step needs its own `step_id` (a step without one gets `step_N`, N being its position). A session with a repeated `step_id` is rejected.
- In a feed CSV, mark at most one post per condition with `commented_post=1` (it is pinned to the top in the replies view). A feed with more is rejected when the session is created.
- Platforms that support callback redirects can return to DICE automatically using the configured return parameter.
- For platforms that do not support fully automatic callbacks (common with Google Forms), participants can still continue with the manual fallback button shown on the bridge page.

### Pre-Feed Page (optional, per step)

A step that shows a feed can show a short lead-in page first, so participants are not dropped
into the feed abruptly. Set `prefeed_title` and/or `prefeed_message` on the step (HTML is
accepted in the message). The page has a single button labelled with the session language's
Start text (`Start` / `Começar`). Leave both blank, or omit them, and the step goes straight to
the feed as before. Steps without a feed never show this page.

```python
dict(
    step_id="step_1",
    channel_type="Insta",
    data_path="https://raw.githubusercontent.com/.../step_1.csv",
    prefeed_title="Next, you will see a social media feed",
    prefeed_message="<p>Scroll through the posts as you normally would.</p>",
),
```

### Shuffling Step Order (optional, per step)

Steps can be shown in a different random order for each participant. Mark a step with
`shuffle=True` (on the `/sessions` form: **Shuffle this step's position**). Marked steps swap
positions at random among the positions of the other marked steps. Unmarked steps always stay
at their own number. The order is drawn once per participant when the session is created, in
the same way as feed posts without a fixed `sequence`. A step moves with its pre-feed page and
its questionnaire.

```python
journey_steps=[
    dict(step_id="step_1", data_path="...step_1.csv"),                # always first
    dict(step_id="step_2", data_path="...step_2.csv", shuffle=True),  # steps 2-4 in random order
    dict(step_id="step_3", data_path="...step_3.csv", shuffle=True),
    dict(step_id="step_4", data_path="...step_4.csv", shuffle=True),
],
```

Notes:
- Mark two or more steps, or none. A session with exactly one marked step is rejected, because
  that step could never move.
- A participant keeps the same condition position in every step, wherever the step lands.
- The order each participant saw is exported as `step_order` (e.g. `step_1, step_3, step_2, step_4`):
  - the last column of the custom export
  - the last column of the `participants` table in the research xlsx/zip
  - `participant.journey_step_order` in oTree's wide CSV
- `round_number` in the exports is the position at which the participant saw that step.

### In-System Questionnaires (optional, per step)

Instead of redirecting to an external survey tool, a step can render its questionnaire directly
inside DICE. This is opt-in per step — leave `questionnaire_mode` unset (or `"external"`) to keep
using the external redirect flow above; nothing changes for existing configs.

```python
dict(
    step_id="step_1",
    channel_type="Insta",
    data_path="https://raw.githubusercontent.com/.../step_1.csv",
    questionnaire_mode="internal",
    questionnaire_id="feed_1_followup",   # any label; included in the export
    questionnaire_title="Your feedback",  # optional; blank uses the session language default
    questionnaire_questions=[
        dict(
            question_id="enjoyment",
            prompt="How much did you enjoy this feed?",
            question_type="likert",       # "single_choice" | "multiple_choice" | "likert" | "open_text"
            likert_min=1,
            likert_max=5,
            likert_min_label="Not at all",
            likert_max_label="Very much",
        ),
        dict(
            question_id="recalled_posts",
            prompt="Which topics do you remember from the posts you just saw?",
            question_type="multiple_choice",
            is_required=False,
            options=[
                dict(value="travel", label="Travel"),
                dict(value="food", label="Food"),
            ],
        ),
        dict(
            question_id="first_impression",
            prompt="What are your first thoughts about this feed?",
            question_type="open_text",
            is_required=False,
        ),
    ],
),
```

Notes:
- `questionnaire_title` is optional. A non-blank value is shown as written. Leave it blank to use
  "A few quick questions" when the session language is `en`, or "Algumas perguntas rápidas" when
  it is `pt-br`. On the `/sessions` form this is the **Questionnaire title** field for that step.
- Single-choice and multiple-choice options render one per line. Likert scales stay horizontal.
- `question_id` is optional; if omitted, one is generated from the step id and question order.
- `is_required` defaults to `True`.
- Answers are stored per question and included in the data export (one row per answered question,
  with `record_type="questionnaire_response"`, alongside the regular per-round feed export rows).
- The custom-export dwell column is `item_dwell_time_seconds`. `duration` inside `viewport_data`
  is decimal seconds, not milliseconds.
- You don't need to hand-write this in `settings.py` to try it out — the **Journey Steps** UI
  described below lets you configure an internal questionnaire for any step directly on the
  `/sessions` create-session screen.

## Running a Real Study Without Editing Code

Besides configuring `journey_steps` in `settings.py` (above), a researcher can configure and
launch a real multi-step study entirely from oTree's native session-creation screen, with no code
changes and no redeploy. This works the same way for every session config (`Twitter`,
`Instagram`, `Stories`, `Linkedin`, `Generic`) — each step renders using that config's own
channel.

1. Go to `/sessions` on your deployed DICE App and click **Create new session**.
2. Pick the session config matching the platform you want (e.g. **Instagram**) and set **Number
   of participants**.
3. Optionally give the session an **Internal session name** (only you see it).
4. **Configure session** is open below, grouped into sections. Every field has a short
   explanation under its name:
   - **Study information**: study name shown to participants, researcher title/name, contact
     email, and participant language (English or Português).
   - **Participant flow**: **Show consent page** / **Show briefing page**, the custom consent
     and briefing texts (HTML is accepted; use **Preview** to check them), and an optional
     completion link shown as a button at the end (e.g. a Prolific completion link).
   - **Journey steps** (see step 5).
   - **Feed display**: CSV column separator (leave on *Detect automatically*), the condition
     column in your CSV, and how much of a post must be visible to count as seen. Only for
     Twitter: search bar text, trending topics sidebar and banner ad. Only for Stories: seconds
     each story is shown.
   - **Recruitment platform**: where the participant ID comes from (Prolific, MTurk, generic or
     a custom name; it is appended to external survey links) and the participation fee.
     The default is now the generic `participant_id` (it used to be `PROLIFIC_PID`). For a
     Prolific study, choose **Prolific (PROLIFIC_PID)** here, or set
     `url_param='PROLIFIC_PID'` in `SESSION_CONFIG_DEFAULTS`, so your survey tool still
     receives the parameter it reads.
   - **Advanced settings** (collapsed, rarely needed): return-link parameter name and the delay
     before opening an external survey.
5. In **Journey steps**, Step 1 is shown; use **+ Add step** for more (up to 6) and **Remove
   step** on the last one. For each step choose **What happens in this step?**, then fill in
   only the fields that appear:
   - *Feed, then questions inside the study*: a **Feed CSV link** (the same raw-link workflow used
     for the CSV template linked above) and **Questions (JSON)** (see the in-form example,
     covering `single_choice`, `multiple_choice`, `likert` and `open_text` questions, the same
     shape as `questionnaire_questions` below), plus an optional **Questionnaire title** (leave
     blank to follow the session language).
   - *Feed, then an external survey*: a Feed CSV link and an **External survey link** (e.g.
     Qualtrics).
   - *Feed only*, *Questions inside the study only* or *External survey only*.

   Every step with a feed also has optional **Pre-feed title** and **Pre-feed message** fields.
   When either is filled in, a page with that text and a Start button is shown just before
   the feed; leave both blank to go straight to the feed.

   At least one step is required; there is no implicit default feed. Missing fields and
   unreadable questions JSON are reported in plain language before the session is created.
6. Click **Create**. Because a session's `journey_steps` are resolved once, at creation, and then
   cached (`session.vars["journey_steps_resolved"]`), each session created this way is an
   immutable snapshot of whatever feeds/questions you configured — starting a new session is how
   you create a new "version," no separate versioning feature is needed.

The `/demo` nav link is hidden since it isn't meant for running real studies; the route still
exists but isn't linked from the admin navigation.

## Persistent Rooms

Researchers can create a persistent room from the **Rooms** tab or from a session's start-links
page. A room has a stable public address of the form `/room/<name>` and can be associated with
one session at a time. The Rooms page shows the current association; the room page shows the
associated session and its monitor link.

Unlike oTree's stock room link, opening a DICE room link only displays a confirmation page.
The button follows the attached session's language (`Start` in English, `Começar` in Portuguese).
The confirmation sentence can be set when the room is created; a blank sentence uses that same
language. The participant slot is assigned only after the visitor submits that button. This prevents
ordinary forum previews and link crawlers from consuming single-use participant slots. Study
consent remains on the participant's existing first page and is not replaced by this confirmation.

To reuse a room, detach its current session from the room page, then create or attach another
unassigned session. Personal participant links already issued for the old session continue to
belong to that old session.

Dynamic rooms require DICE's pinned local fork of oTree 5.11.5 in
`software/DICE/vendor/otree-5.11.5`. Install dependencies from
`software/DICE/requirements.txt`; do not replace the editable oTree requirement with an upstream
PyPI release, because the upstream release does not load database-created room names or defer
assignment until the Start submission.

`DynamicRoom` stores each room and its optional confirmation sentence. For a local development
database created before that sentence column existed, run `otree resetdb` before testing this
feature. Before deploying against a database containing live data, export/backup it and apply an
approved schema-migration procedure; `otree resetdb` deletes all study data.

### Instagram CSV columns

Organic (non-sponsored) posts use: `username`, `user_image`, `user_description`,
`user_followers`, `media`, `text`, `likes`, `replies`, `reposts`, `datetime`
(`DD.MM.YY HH:MM`), `condition`, `doc_id`. Sponsored/CTA posts additionally set `sponsored`
(truthy) plus `target` (click-through URL), `handle`, and `alt_text`. Other channels
(`Twitter`, `Stories`, `Linkedin`, `Generic`) expect their own column sets — see the
corresponding `T_Item_*.html` template in `software/DICE/DICE/`.

## Recommended Setup

1. **Prolific:** DICE is optimized for Prolific. 
2. **Qualtrics:** Even though you can also use other tools or program a questionnaire directly in oTree, we recommend to use Qualtrics to append a questionnaire to the DICE browsing task.
3. **Github:** To display images or gifs in your feed, you need to provide URLs (within your `*.csv` file) directing to publicly available images. To create URLs for your own visuals as well as the above-mentioned `*.csv` file, you need to upload these files somewhere. Github is a versatile, transparent and easy-to-use platform to do so. You can create an account in a matter of a few clicks.

## Localization

DICE supports configurable UI language for the oTree codebase in [`software/DICE/settings.py`](software/DICE/settings.py).

- **Configuration:** set `language = 'pt-br'` in `SESSION_CONFIGS` or `SESSION_CONFIG_DEFAULTS`, or pick it from the **Language** dropdown on the `/sessions` create-session screen.
- **Supported values:** `en` (default), `pt-br` (also accepts `pt_br`; matching is case-insensitive).
- **What is translated:** fixed UI chrome (navigation labels, buttons, default consent form, debrief boilerplate, accessibility strings, and JavaScript fallback messages).
- **What is not translated:** CSV feed content, `study_name`, `briefing`, custom `consent_form`, and external survey tools such as Qualtrics. Provide those in the target language manually.


## DICE-Lite

If you prefer working directly with code rather than using the GUI-based DICE App, check out [**DICE-Lite**](https://github.com/Howquez/DICE-lite) — a trimmed-down, code-centric version of DICE. It provides a generic, customizable microblogging-style feed that you can adapt or redesign as needed while maintaining core dwell-time measurement functionality. DICE-Lite is ideal for researchers already familiar with oTree who want full control over templates and logic.

## Questions & Community

Have a question, idea, or something to share? Head over to [**GitHub Discussions**](https://github.com/Howquez/DICE/discussions) — we'd love to hear from you.

## Resources & Links

- Read the [docs](https://www.dice-app.org/docs/).
- Shiny app to [pre-process DICE's data](https://dice-app.shinyapps.io/DICE-Preprocessing/).
- Code licensed under [Creative Commons Attribution-NonCommercial-ShareAlike 4.0 International](LICENSE) with added citation requirement:
- Please cite as: _Roggenkamp, H., Boegershausen, J., & Hildebrand, C. (2026). DICE: Advancing Social Media Research Through Digital In-Context Experiments. Journal of Marketing. https://doi.org/10.1177/00222429251371702_ or check `Cite this repository` to the right.
- Also cite [Chen, Schonger, and Wickens (2016)](https://doi.org/doi.org/10.1016/j.jbef.2015.12.001)
- [DICE Configurator App Repository](https://github.com/Howquez/oFeeds-config)
- [OSF](https://osf.io/jcxvk/)
<!-- - Shiny app to [encode DICE's input](https://dice-app.shinyapps.io/DICE-input-encoding/) `*.csv` file. -->


<!--
## 🧵 Mimic Social Media Feeds with _oTweet_
![Screenshot of oCom App](misc/img/screenshot_oTweet.png?raw=true "Shop Interface")
[otreezip file](oTweet/oTweet.otreezip)


## 🗞️ Mimic News Feeds with _oNovitas_
![Screenshot of oNovitas App](misc/img/screenshot_oNovitas.png?raw=true "News Feed")
[otreezip file](oNovitas/oNovitas.otreezip)

## 🛒 Mimic Web Shops with _oCom_
![Screenshot of oCom App](misc/img/screenshot_oCom.png?raw=true "Shop Interface")
[otreezip file](oCom/oCom.otreezip)
-->