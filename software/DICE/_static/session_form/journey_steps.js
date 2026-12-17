/*
 * Journey steps on the create-session form.
 *
 * For each config, builds one card per step from #journey-slot-template, prefilled from the
 * .journey-initial spans (one per slot, in order). Researchers add steps at the end and remove
 * the last one, so slots never have gaps. A step-type select decides which inputs are shown;
 * inputs of other types are disabled so they are not submitted. Posted names match what
 * session_config_steps.build_steps_from_numbered_fields reads: {config}.step_N_{field}.
 * The number of .journey-initial spans is the step limit (MAX_CONFIGURABLE_JOURNEY_STEPS).
 *
 * Exposes window.DiceJourneySteps:
 *   validate(configName) -> list of plain-language problems (incl. exactly one shuffled step)
 *   fillUnusedFields(configName, formData) -> sets '' for every step field not being posted
 */
(function () {
    'use strict';

    const STEP_FIELDS = [
        'feed_csv_url', 'survey_link', 'questionnaire_json', 'questionnaire_title',
        'prefeed_title', 'prefeed_message',
    ];
    // Same text as DICE/step_order.py ONE_SHUFFLED_STEP_MESSAGE (server-side check).
    const ONE_SHUFFLED_STEP_MESSAGE = "Only one step is marked 'Shuffle this step's position'. " +
        'Mark two or more steps to shuffle them among themselves, or none to keep the order as listed.';
    const PARTS_BY_TYPE = {
        feed_questions: ['feed', 'questions'],
        feed_survey: ['feed', 'survey'],
        feed_only: ['feed'],
        questions_only: ['questions'],
        survey_only: ['survey'],
    };

    function inferType(initial) {
        if (initial.feed && initial.questions) return 'feed_questions';
        if (initial.feed && initial.survey) return 'feed_survey';
        if (initial.feed) return 'feed_only';
        if (initial.questions) return 'questions_only';
        if (initial.survey) return 'survey_only';
        return 'feed_questions';
    }

    function readInitialSlots(container) {
        return Array.from(container.querySelectorAll('.journey-initial > span')).map(function (span) {
            return {
                feed: span.dataset.feed || '',
                survey: span.dataset.survey || '',
                questions: span.dataset.questions || '',
                title: span.dataset.title || '',
                prefeedTitle: span.dataset.prefeedTitle || '',
                prefeedMessage: span.dataset.prefeedMessage || '',
                // Same rule as session_config_steps.parse_flag.
                shuffle: ['1', 'true', 'yes', 'on'].indexOf((span.dataset.shuffle || '').trim().toLowerCase()) !== -1,
            };
        });
    }

    function maxSteps(container) {
        return container.querySelectorAll('.journey-initial > span').length;
    }

    function containerFor(configName) {
        return document.querySelector('.journey-steps[data-config-name="' + CSS.escape(configName) + '"]');
    }

    function applyType(slot) {
        const visibleParts = PARTS_BY_TYPE[slot.querySelector('.journey-step-type').value];
        slot.querySelectorAll('[data-part]').forEach(function (part) {
            const shown = visibleParts.indexOf(part.dataset.part) !== -1;
            part.hidden = !shown;
            part.querySelectorAll('[data-field]').forEach(function (input) { input.disabled = !shown; });
        });
    }

    function buildSlot(configName, slotNumber, initial) {
        const template = document.getElementById('journey-slot-template');
        const slot = template.content.firstElementChild.cloneNode(true);
        const values = {
            feed_csv_url: initial.feed,
            survey_link: initial.survey,
            questionnaire_json: initial.questions,
            questionnaire_title: initial.title,
            prefeed_title: initial.prefeedTitle,
            prefeed_message: initial.prefeedMessage,
        };
        slot.querySelector('.journey-slot-number').textContent = String(slotNumber);
        slot.querySelectorAll('[data-field]').forEach(function (input) {
            input.name = configName + '.step_' + slotNumber + '_' + input.dataset.field;
            // An unchecked box is not posted, which oTree saves as False.
            if (input.type === 'checkbox') input.checked = Boolean(initial.shuffle);
            else input.value = values[input.dataset.field] || '';
        });
        const typeSelect = slot.querySelector('.journey-step-type');
        typeSelect.value = inferType(initial);
        typeSelect.addEventListener('change', function () { applyType(slot); });
        applyType(slot);
        return slot;
    }

    function refreshButtons(container) {
        const slots = container.querySelectorAll('.journey-slot');
        slots.forEach(function (slot, index) {
            slot.querySelector('.journey-remove-step').hidden = slots.length === 1 || index !== slots.length - 1;
        });
        container.querySelector('.journey-add-step').hidden = slots.length >= maxSteps(container);
    }

    function setUp(container) {
        const configName = container.dataset.configName;
        const list = container.querySelector('.journey-slot-list');
        const initialSlots = readInitialSlots(container);
        let lastUsed = 0;
        initialSlots.forEach(function (initial, index) {
            if (initial.feed || initial.survey || initial.questions) lastUsed = index + 1;
        });
        const empty = {
            feed: '', survey: '', questions: '', title: '', prefeedTitle: '', prefeedMessage: '', shuffle: false,
        };
        for (let n = 1; n <= Math.max(1, lastUsed); n++) {
            list.appendChild(buildSlot(configName, n, initialSlots[n - 1] || empty));
        }

        container.querySelector('.journey-add-step').addEventListener('click', function () {
            const next = list.querySelectorAll('.journey-slot').length + 1;
            if (next <= maxSteps(container)) list.appendChild(buildSlot(configName, next, empty));
            refreshButtons(container);
        });
        list.addEventListener('click', function (event) {
            if (event.target.classList.contains('journey-remove-step')) {
                event.target.closest('.journey-slot').remove();
                refreshButtons(container);
            }
        });
        refreshButtons(container);
    }

    function validateQuestions(text, stepLabel) {
        let parsed;
        try {
            parsed = JSON.parse(text);
        } catch (error) {
            return stepLabel + ': the questions (JSON) could not be read. ' + error.message +
                '. Compare it with the example above (quotes, commas and brackets).';
        }
        if (!Array.isArray(parsed) || parsed.length === 0) {
            return stepLabel + ': the questions (JSON) must be a list of questions between [ and ].';
        }
        return null;
    }

    function validate(configName) {
        const container = containerFor(configName);
        if (!container) return [];
        const problems = [];
        const slots = container.querySelectorAll('.journey-slot');
        slots.forEach(function (slot, index) {
            const stepLabel = 'Step ' + (index + 1);
            slot.querySelectorAll('[data-part]:not([hidden]):not([data-optional]) [data-field]').forEach(function (input) {
                if (!input.value.trim()) problems.push(stepLabel + ': "' + input.dataset.label + '" is empty.');
            });
            const questions = slot.querySelector('[data-field="questionnaire_json"]');
            if (!questions.disabled && questions.value.trim()) {
                const problem = validateQuestions(questions.value, stepLabel);
                if (problem) problems.push(problem);
            }
        });
        if (slots.length === 0) problems.push('Add at least one journey step.');
        if (container.querySelectorAll('.journey-slot [data-field="shuffle"]:checked').length === 1) {
            problems.push(ONE_SHUFFLED_STEP_MESSAGE);
        }
        return problems;
    }

    function fillUnusedFields(configName, formData) {
        const container = containerFor(configName);
        if (!container) return;
        for (let n = 1; n <= maxSteps(container); n++) {
            STEP_FIELDS.forEach(function (field) {
                const name = configName + '.step_' + n + '_' + field;
                if (!(name in formData)) formData[name] = '';
            });
        }
    }

    document.addEventListener('DOMContentLoaded', function () {
        document.querySelectorAll('.journey-steps').forEach(setUp);
    });

    window.DiceJourneySteps = { validate: validate, fillUnusedFields: fillUnusedFields };
})();
