---
name: ha-automation-troubleshooter
description: Use when a Home Assistant automation or script is not doing what it should, for example "my automation never fires", "it worked yesterday and stopped", "the light turns on at random times", "it runs twice", "it fires after every restart", or when someone pastes an automation trace or a log error. Walks through the causes in the order that finds most problems fastest.
---

# Find out why a Home Assistant automation misbehaves

Work through the questions in order and stop at the first one that explains it. Ask the person for the automation YAML (three-dot menu > Edit in YAML) and, as soon as it is relevant, the trace. Do not guess at a cause you can check.

## 1. Did it start at all?

- **Is it on?** An automation that is turned off never runs. It shows as disabled in Settings > Automations & scenes. Developer tools > States, filtered on `automation.`, shows each one's state (`on` / `off`) and its `last_triggered` attribute.
- **Open the traces**: the automation > three-dot menu > Traces. No trace for the time it should have run means the trigger never fired: go to step 2. A trace that stops early means a condition or an action stopped it: go to step 3. Only the last 5 runs are kept unless the automation sets `trace: {stored_traces: 20}`.
- **Was it edited in a file and not reloaded?** Changes to `automations.yaml` take effect only after Developer tools > YAML > Automations (reload) or a restart. Saving in the UI reloads by itself.

## 2. The trigger never fired

Check the trigger against what really happened (the Activity panel in the sidebar, called Logbook in older versions, or the entity's History graph):

- **Unquoted state values**: `to: on` is read as true and never matches. It must be `to: "on"`.
- **Wrong state word**: states are lower case and integration specific. A cover is `open` / `closed`, a person is `home` / `not_home` / a zone name, a binary sensor is `on` / `off` even when the UI shows "Detected" or "Open". Developer tools > States shows the real value.
- **It was already in that state**: state and numeric_state triggers fire on a change. `numeric_state` fires only when the value crosses the threshold, not while it stays above it.
- **`for:` kept restarting**: any change, including a flicker through `unavailable`, restarts the countdown.
- **Typo in the entity ID**, or the entity was renamed (the old ID in the YAML no longer exists; the editor shows it as unknown).
- **Time zone**: time triggers use the server's time zone (Settings > System > General). Check it after a move or a fresh install.
- **Sun triggers with an offset** use the sign you wrote: `offset: "-00:30:00"` is 30 minutes before.
- **Template triggers** fire only when the template changes from false to true; if it is already true when saved, it waits for the next false-to-true.
- **Device triggers** stop working after a device is removed and re-added (new `device_id`). Rewrite as an entity state trigger.

## 3. It started but stopped or did the wrong thing

Read the trace step by step (the timeline view says which condition was false and which action errored):

- **A condition was false**: check each condition with the values at that moment (the trace shows them). Time conditions with `after` later than `before` span midnight; that is allowed, but check it is what they meant.
- **"After sunset" stopped working after midnight**: a sun condition with only `after: sunset` compares with today's sunset, so it is false from midnight to sunset. For "when it is dark" use `after: sunset` together with `before: sunrise` (Home Assistant evaluates exactly that pair as the night, across midnight), or `condition: state` with `entity_id: sun.sun` and `state: "below_horizon"`.
- **"Already running" in the log**: `mode: single` dropped the second start. Use `restart` for motion lights, `queued` for things that must each happen.
- **An action failed** (entity unavailable, action not found, wrong field): the trace and Settings > System > Logs show the error. Fix the action, or add `continue_on_error: true` to an action that may fail harmlessly so the rest still runs.
- **A wait timed out**: `wait_for_trigger` / `wait_template` with `timeout:` and `continue_on_timeout: true` (the default) carry on after the timeout. Check `wait.trigger` (none after a timeout) or `wait.completed`.
- **The template result is not what they think**: test it in Developer tools > Template with the real entities. Use the `ha-template-helper` skill if one is available.

## 4. It fires when it should not

- **After every restart or Wi-Fi drop**: the entity went `unavailable` and came back. Add `not_from: ["unavailable", "unknown"]` to the trigger (and `not_to` for the reverse).
- **On attribute changes**: a state trigger with no `to` / `from` also fires when only an attribute changed (brightness, battery). Add `to: null` or a real `to:`.
- **Runs twice**: two automations do the same thing (search for the entity in Settings > Automations), or the same automation exists in both the UI and a YAML package.
- **Random times**: a flaky sensor. Look at the history graph for short spikes, then add `for:` or a numeric threshold with a margin.

## What to ask the person to paste

Everything needed can be copied from the Home Assistant screens. Never ask for passwords or access tokens.

- The automation: three-dot menu > Edit in YAML, copy all.
- The trace: the automation > three-dot menu > Traces, pick the run, three-dot menu > Download trace (or copy the step that failed from the timeline).
- The trigger entity's current state and attributes: Developer tools > States, filter on the entity ID.
- What happened around that time: the entity's History graph, or the Activity panel (Logbook).
- Errors: Settings > System > Logs, the lines that mention the automation or the entity.

## Finish

State the cause in one sentence, give the corrected YAML as one complete block, and tell them how to confirm the fix (trigger it for real, then open the newest trace). If you could not find the cause, say what you ruled out and what to capture next time it happens.
