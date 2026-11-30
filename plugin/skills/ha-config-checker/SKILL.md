---
name: ha-config-checker
description: Use when someone wants Home Assistant YAML checked before they paste or save it, for example "is this automation correct?", "why does Home Assistant say my configuration is invalid?", "update my old automations to the new syntax", or after writing a new automation, script or template. Finds old 2023-style syntax, unquoted on/off values that silently never match, templates that break when a sensor is unavailable, and the mistakes Home Assistant's validator rejects.
---

# Check Home Assistant YAML

## Steps

1. **Read the YAML against the checklist below, line by line.** Do not skim: the most common faults (an unquoted `on`, a `| float` with no default) are one word long.
2. **Explain each finding in plain words and give the corrected YAML** as one complete block the person can paste. Do not hand back a diff for them to apply by hand.
3. **Read the corrected version once more** against the same list.
4. **Say honestly how it was checked**: by reading, not by Home Assistant. Then tell them how to let Home Assistant confirm it:
   - In the automation editor (three-dot menu > Edit in YAML), Save refuses YAML it cannot accept and names the problem.
   - For files (`automations.yaml`, `scripts.yaml`, `configuration.yaml`): Developer tools > YAML > Check configuration, then reload only if it says the configuration is valid.
   - After saving, Settings > System > Repairs and Settings > System > Logs show anything Home Assistant still dislikes.

## The checklist

Errors (it will not work as intended):
- `to: on` / `state: off` / `from: yes` without quotes: YAML turns them into true / false, so the trigger or condition never matches. Quote them: `to: "on"`.
- YAML that does not parse: indentation must be two spaces per level, never tabs; a list item `- ` lines up under its parent key; a value that starts with `{`, `[`, `*`, `&`, `!`, `%` or `@` needs quotes; a template on one line needs quotes around the whole `"{{ ... }}"`.
- Keys Home Assistant rejects: misspellings (`entity-id`, `to_state`, `servce`), a trigger type that does not exist, a state trigger without `entity_id`, a duration that is not `"HH:MM:SS"` or `minutes: 10`.
- Templates that do not compile: unbalanced `{{ }}` or `{% %}`, a missing `{% endif %}` / `{% endfor %}`, a filter that does not exist.
- An `entity_id` that does not look like `domain.object_id` (lower case, underscores, one dot).

Warnings (works today, will bite later):
- Old syntax: top-level `trigger:` / `condition:` / `action:`, `platform:` in triggers, `service:` in actions, `data_template:`.
- `| float` or `| int` with no default, or `float(states(...))`: the automation errors whenever the sensor is `unavailable`. Use `| float(0)` or check `has_value(...)` first.
- `states.sensor.x.state`: errors before the entity exists; `states('sensor.x')` returns `unknown` instead.

Information:
- No `mode:` (defaults to `single`, which drops a second start with a warning in the log).
- State triggers with a `to:` that turns something on or alerts, without `not_from: ["unavailable", "unknown"]`: they fire after a restart or a Wi-Fi drop.
- Device triggers (`device_id`), which break when the device is re-paired.
- `entity_id` inside `data:` instead of `target:`.

## Checking the whole configuration

When Home Assistant says the configuration is invalid, ask for the exact message from Developer tools > YAML > Check configuration (or from Settings > System > Logs). It names the file and usually the line. Read that part of the file against the checklist. Never ask for passwords or access tokens; nothing here needs them.

## Converting old automations

When asked to modernise a file: rewrite every old-syntax line in one pass (plural top-level keys, `trigger:` for `platform:`, `action:` for `service:`, `target:` for `entity_id` in `data:`), keep every `id:` exactly as it was (the UI editor and traces depend on it), read the result against the checklist, and remind them to make a backup copy of the file first, run Check configuration, and reload automations after saving.
