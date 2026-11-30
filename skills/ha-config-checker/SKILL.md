---
name: ha-config-checker
description: Use when someone wants Home Assistant YAML checked before they paste or save it, for example "is this automation correct?", "why does Home Assistant say my configuration is invalid?", "update my old automations to the new syntax", or after writing a new automation, script or template. Finds old 2023-style syntax, unquoted on/off values that silently never match, templates that break when a sensor is unavailable, and, where the Home Assistant Python package is installed, runs the YAML through Home Assistant's own validators.
---

# Check Home Assistant YAML

## Steps

1. **Save the YAML to a file** in a temporary folder (one automation, a whole `automations.yaml`, or `scripts.yaml` all work).
2. **Run the checker** that ships with this skill:

   ```bash
   python "<this skill's base directory>/scripts/check_ha_yaml.py" path/to/file.yaml
   ```

   On Windows use `python` or `py`; on macOS and Linux `python3` if `python` is missing.

   - It needs Python 3 and PyYAML (`python -m pip install pyyaml`).
   - If the `homeassistant` Python package is also installed, it runs a deep check with Home Assistant's own automation, script and template validators. It runs a control test first, so a validator that accepts everything is caught.
   - The output lists `ERROR`, `WARN` and `INFO` lines and a summary. Exit code 1 means errors.
   - If you cannot run commands (for example in a chat without a computer), do the same checks by reading the YAML against the list below, and say plainly that it was checked by reading, not by Home Assistant.
3. **Explain each finding in plain words and give the corrected YAML** as one complete block the person can paste. Do not hand back a diff for them to apply by hand.
4. **Re-run the checker on the corrected version** and report the result honestly, including "deep check skipped" when it was.

## What the checker and you look for

Errors (it will not work as intended):
- `to: on` / `state: off` / `from: yes` without quotes: YAML turns them into true / false, so the trigger or condition never matches. Quote them.
- YAML that does not parse (usually indentation: two spaces per level, no tabs; a list item `- ` lined up under its parent key).
- Anything Home Assistant's validator rejects: misspelled keys (`entity-id`, `to_state`), a trigger type that does not exist, a missing `entity_id`, a malformed duration.
- Templates that do not compile (unbalanced `{{ }}`, unknown filters).

Warnings (works today, will bite later):
- Old syntax: top-level `trigger:` / `condition:` / `action:`, `platform:` in triggers, `service:` in actions, `data_template:`.
- `| float` or `| int` with no default, or `float(states(...))`: the automation errors whenever the sensor is `unavailable`.
- `states.sensor.x.state`: errors before the entity exists; `states('sensor.x')` returns `unknown` instead.

Information:
- No `mode:` (defaults to `single`).
- State triggers without `not_from: ["unavailable", "unknown"]`.
- Device triggers (`device_id`), which break when the device is re-paired.
- `entity_id` inside `data:` instead of `target:`.

## Checking the person's whole configuration on their server

The person's Home Assistant can check its own configuration (the same as Developer tools > YAML > Check configuration). Only if they have set `HA_URL` and `HA_TOKEN` themselves:

```bash
python "<this skill's base directory>/scripts/check_ha_yaml.py" --server-check
```

This makes one read-only call to their own server and changes nothing. Never ask for the token in chat.

## Converting old automations

When asked to modernise a file: run the checker, rewrite every `WARN` about old syntax in one pass (plural top-level keys, `trigger:` for `platform:`, `action:` for `service:`, `target:` for `entity_id` in `data:`), keep every `id:` exactly as it was (the UI editor and traces depend on it), run the checker again, and remind them to make a backup copy of the file first and reload automations after saving.
