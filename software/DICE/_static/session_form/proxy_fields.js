/*
 * Friendly controls for the create-session form (_templates/otree/includes/session_form/).
 *
 * oTree reads only inputs named "{config}.{field}". Where the researcher-facing control does
 * not match the stored value, a visible control without a name writes into the hidden input
 * oTree reads:
 *   data-invert-into   checkbox "Show X"   -> hidden skip_X ("1" = skip, "" = show)
 *   data-choice-into   preset select       -> hidden value; "__custom__" reveals data-custom-into
 *   data-seconds-into  seconds input       -> hidden milliseconds
 * Also: select[data-initial] starts on that value (adding it as an option labelled by
 * data-other-label when it is not a preset), and data-preview-for toggles an HTML preview.
 * While "Custom" is chosen, the custom input gets data-required-label from the select's
 * data-custom-required-label, so an empty name is reported before submit.
 */
(function () {
    'use strict';

    const CUSTOM = '__custom__';

    function hiddenInput(form, name) {
        return form.querySelector('input[type="hidden"][name="' + CSS.escape(name) + '"]');
    }

    function setUpInvertedCheckboxes(form) {
        form.querySelectorAll('[data-invert-into]').forEach(function (checkbox) {
            const target = hiddenInput(form, checkbox.dataset.invertInto);
            const sync = function () { target.value = checkbox.checked ? '' : '1'; };
            checkbox.addEventListener('change', sync);
            sync();
        });
    }

    function setUpInitialSelects(form) {
        form.querySelectorAll('select[data-initial]').forEach(function (select) {
            const initial = select.dataset.initial;
            const known = Array.from(select.options).some(function (o) { return o.value === initial; });
            if (!known && initial !== '') {
                // A settings.py value outside the presets: keep it instead of posting the first option.
                const label = select.dataset.otherLabel || '{value} (current setting)';
                select.add(new Option(label.replace('{value}', initial), initial));
            }
            if (known || initial !== '') {
                select.value = initial;
            }
        });
    }

    function setUpPresetChoices(form) {
        form.querySelectorAll('[data-choice-into]').forEach(function (select) {
            const name = select.dataset.choiceInto;
            const target = hiddenInput(form, name);
            const custom = form.querySelector('[data-custom-into="' + CSS.escape(name) + '"]');
            const presets = Array.from(select.options).map(function (o) { return o.value; });

            if (target.value && presets.indexOf(target.value) === -1) {
                select.value = CUSTOM;
                custom.value = target.value;
            } else if (target.value) {
                select.value = target.value;
            }

            const sync = function () {
                const isCustom = select.value === CUSTOM;
                custom.hidden = !isCustom;
                target.value = isCustom ? custom.value.trim() : select.value;
                // While Custom is chosen the typed name is required (checked by create_session.js).
                if (isCustom) {
                    custom.dataset.requiredLabel = select.dataset.customRequiredLabel || 'Custom value';
                } else {
                    delete custom.dataset.requiredLabel;
                }
            };
            select.addEventListener('change', sync);
            custom.addEventListener('input', sync);
            sync();
        });
    }

    function setUpSecondsFields(form) {
        form.querySelectorAll('[data-seconds-into]').forEach(function (input) {
            const target = hiddenInput(form, input.dataset.secondsInto);
            const milliseconds = parseInt(target.value, 10);
            if (!isNaN(milliseconds)) {
                input.value = String(milliseconds / 1000);
            }
            input.addEventListener('input', function () {
                const seconds = parseFloat(input.value);
                target.value = isNaN(seconds) ? '' : String(Math.round(seconds * 1000));
            });
        });
    }

    function setUpPreviews(form) {
        form.querySelectorAll('[data-preview-for]').forEach(function (button) {
            const source = document.getElementById(button.dataset.previewFor);
            const preview = form.querySelector('[data-preview-of="' + CSS.escape(button.dataset.previewFor) + '"]');
            button.addEventListener('click', function () {
                const opening = preview.hidden;
                // The researcher previews their own HTML in their own admin page.
                preview.innerHTML = opening ? (source.value.trim() || '<em>' + (button.dataset.emptyText || '(empty)') + '</em>') : '';
                preview.hidden = !opening;
                button.textContent = opening ? 'Hide preview' : 'Preview';
            });
        });
    }

    document.addEventListener('DOMContentLoaded', function () {
        const form = document.getElementById('form');
        if (!form) {
            return;
        }
        setUpInvertedCheckboxes(form);
        setUpInitialSelects(form);
        setUpPresetChoices(form);
        setUpSecondsFields(form);
        setUpPreviews(form);
    });
})();
