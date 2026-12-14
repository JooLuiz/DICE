/*
 * Submit flow for the create-session form (replaces oTree's inline script).
 *
 * Shows only the selected config's settings, checks that config in the browser (required
 * fields, browser input rules, journey steps), then sends the form over the /create_session
 * websocket. Server answers are shown in plain language: field errors use the friendly labels
 * from the form's data-field-labels, and failures show the message with the Python traceback
 * folded under "Technical details".
 */
(function () {
    'use strict';

    function showSessionConfigInfo(configName) {
        $('.config').hide();
        $('#config-' + configName).show();
        $('.lcm').hide();
        $('#lcm-' + configName).show();
    }

    function fieldLabels(form) {
        try {
            return JSON.parse(form.dataset.fieldLabels || '{}');
        } catch (error) {
            return {};
        }
    }

    function showProblems($box, heading, problems) {
        $box.empty();
        $box.append($('<p class="mb-1">').append($('<b>').text(heading)));
        const $list = $('<ul class="mb-0">');
        problems.forEach(function (problem) { $list.append($('<li>').text(problem)); });
        $box.append($list).show();
        $box[0].scrollIntoView({ behavior: 'smooth', block: 'center' });
    }

    function showFailure($box, message, traceback) {
        $box.empty();
        $box.append($('<p class="mb-1">').append($('<b>').text('The session could not be created.')));
        $box.append($('<p class="mb-1">').text(message));
        if (traceback) {
            const $details = $('<details>').append($('<summary>').text('Technical details'));
            $details.append($('<pre class="mb-0">').text(traceback));
            $box.append($details);
        }
        $box.show();
    }

    function browserProblems(configElement) {
        const problems = [];
        let firstInvalid = null;
        configElement.querySelectorAll('input, select, textarea').forEach(function (input) {
            if (input.disabled || input.type === 'hidden' || input.checkValidity()) return;
            firstInvalid = firstInvalid || input;
        });
        configElement.querySelectorAll('[data-required-label]').forEach(function (input) {
            if (!input.value.trim()) problems.push('"' + input.dataset.requiredLabel + '" is required.');
        });
        if (firstInvalid) {
            // Open collapsed sections (e.g. Advanced settings) so the browser can show the bubble.
            for (let details = firstInvalid.closest('details'); details; details = details.parentElement.closest('details')) {
                details.open = true;
            }
            firstInvalid.reportValidity();
            problems.push('One of the fields has an invalid value (highlighted on the page).');
        }
        return problems;
    }

    function validationMessages(errors, labels) {
        return Object.keys(errors).map(function (field) {
            const shortName = field.indexOf('.') === -1 ? field : field.split('.').pop();
            const messages = [].concat(errors[field]).join(' ');
            return (labels[shortName] || shortName) + ': ' + messages;
        });
    }

    $(document).ready(function () {
        const form = document.getElementById('form');
        const labels = fieldLabels(form);
        const $dropdown = $('[name=session_config]');
        const $error = $('#create-session-error');
        const $wait = $('#create-session-wait');
        const $button = $('#btn-create-session');
        const socket = makeReconnectingWebSocket('/create_session');

        $('.config').hide();
        $('.lcm').hide();
        if ($dropdown.val()) showSessionConfigInfo($dropdown.val());
        $dropdown.change(function () { showSessionConfigInfo($dropdown.val()); });

        form.querySelectorAll('[data-bs-toggle="tooltip"]').forEach(function (infoButton) {
            new bootstrap.Tooltip(infoButton);
        });

        $button.click(function (event) {
            event.preventDefault();
            $error.hide();
            const configName = $dropdown.val();
            const configElement = document.getElementById('config-' + configName);
            const problems = configElement ? browserProblems(configElement) : [];
            problems.push.apply(problems, window.DiceJourneySteps.validate(configName));
            if (problems.length) {
                showProblems($error, 'Please fix the following before creating the session:', problems);
                return;
            }

            $button.prop('disabled', true);
            $wait.show();
            const formData = {};
            $('#form').serializeArray().forEach(function (entry) { formData[entry.name] = entry.value; });
            // Removed or hidden step fields are posted blank so they clear settings.py values.
            window.DiceJourneySteps.fillUnusedFields(configName, formData);
            socket.send(JSON.stringify(formData));
        });

        socket.onmessage = function (message) {
            $wait.hide();
            const data = JSON.parse(message.data);
            if (data.session_url) {
                $error.hide();
                window.location.href = data.session_url;
                return; // keep the button disabled while the browser navigates
            }
            if (data.validation_errors) {
                showProblems($error, 'Please fix the following before creating the session:',
                    validationMessages(data.validation_errors, labels));
            } else if (data.traceback || data.error) {
                showFailure($error, String(data.error || '').replace(/^Failed to create session:\s*/, ''), data.traceback);
            } else {
                showFailure($error, 'Unexpected answer from the server.', message.data);
            }
            $button.prop('disabled', false);
        };
    });
})();
