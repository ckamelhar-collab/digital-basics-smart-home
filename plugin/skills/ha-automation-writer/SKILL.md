---
name: ha-automation-writer
description: Use when someone wants a Home Assistant automation or script written or changed, for example "turn the hallway light on when motion is detected after sunset", "notify my phone if the garage door is open for 10 minutes", "make this automation also work on weekends", or when they paste an automation and ask to extend it. Produces YAML in the current Home Assistant syntax (triggers / conditions / actions, trigger:, action:) that can be pasted into the automation editor.
---

# Write Home Assistant automations in the current syntax

Home Assistant changed its automation syntax in 2024 (plural `triggers:`, `conditions:`, `actions:`; `trigger: state` instead of `platform: state`; `action: light.turn_on` instead of `service: light.turn_on`). The old form still loads, but most examples online, and most AI answers, still use it. Always write the current form. Full reference with examples: `references/syntax.md`. Read it before writing anything beyond a two-line automation.

## Steps

1. **Get the real entity IDs.** Never invent `light.living_room` and hope. Ask for the entity IDs: Settings > Devices & services > Entities, or Developer tools > States, where they can filter by name and copy the IDs into the chat. If they cannot look them up right now, write clear placeholders such as `light.REPLACE_hallway` and say which ones to replace.
2. **Pin down the behaviour in one sentence** before writing YAML: what starts it, what must be true, what happens, and what should happen if it starts again while running (that decides `mode`). Ask one short question if any of these is unclear. Do not ask about things with a sensible default.
3. **Write the YAML** following `references/syntax.md`:
   - `alias`, a one-line `description`, `mode`, then `triggers`, `conditions`, `actions`.
   - Quote every state value: `to: "on"`, `to: "off"`, `state: "home"`. Unquoted `on` / `off` / `yes` / `no` are read by YAML as true / false and the automation silently never matches.
   - Use `target:` with `entity_id`, `area_id`, `device_id`, `floor_id` or `label_id`; put options in `data:`.
   - Prefer entity-based triggers over device triggers (`device_id` triggers break when a device is re-paired).
   - Add `not_from: ["unavailable", "unknown"]` to every state trigger with a `to:` that turns something on, opens something or sends an alert, so a restart or a Wi-Fi drop does not fire it. Leave it out only when the automation is meant to react to a device coming back online.
   - Use `id:` on triggers plus `condition: trigger` when one automation handles several triggers.
   - Use durations as `"HH:MM:SS"` or as `minutes: 10`.
4. **Check it before handing it over.** Go through the checklist in the `ha-config-checker` skill line by line: every state value quoted, no old syntax, every `| float` / `| int` with a default, `not_from` on state triggers that turn something on or alert, `mode` set, indentation two spaces per level. Fix what you find. Tell the person it was checked by reading, and that Home Assistant itself has the final word: the automation editor refuses to save YAML it cannot accept, and Developer tools > YAML > Check configuration checks a YAML file before a reload.
5. **Hand it over with install steps** in plain words:
   - UI: Settings > Automations & scenes > Create automation > Create new automation > three-dot menu > Edit in YAML > paste > Save.
   - YAML file: add it to `automations.yaml` as a list item (with a unique `id:`), then Developer tools > YAML > Automations (reload).
   - How to test it: the three-dot menu > Run actions runs the actions only (it skips triggers and conditions); to test the trigger, change the entity in Developer tools > States or do the real thing, then open the automation's Traces.

## Rules

- Answer in the language the person writes in. YAML keys, entity IDs and action names stay in English.
- Never write automations that unlock doors, disarm alarms or open garage doors on a trigger the person did not explicitly ask for. When they do ask for one, add a notification action so they know it happened.
- Writing YAML is always safe; saving and running it on their system is their call.
- If a request needs an integration they may not have (a price sensor, a presence sensor, a mobile app notifier), say so and name what it needs.
- Never ask for passwords or access tokens. Everything this skill needs can be copied from the Home Assistant screens.
