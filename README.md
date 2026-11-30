# Smart Home Helper by Digital Basics

A Claude plugin for people who run [Home Assistant](https://www.home-assistant.io/). It writes automations, scripts and templates in the **current** YAML syntax, checks YAML before you paste it in, finds out why an automation does not fire, and builds energy automations for solar panels, home batteries and dynamic tariffs.

Most automation examples online, and most AI answers, still use the syntax Home Assistant replaced in 2024 (`platform:`, `service:`, singular `trigger:` / `action:`). This plugin writes the current form, and its checker runs your YAML through Home Assistant's own validators when you have the `homeassistant` Python package installed.

## Install

In Claude Code (2.1.275 or later):

```
/plugin install digital-basics-smart-home --marketplace ckamelhar-collab/digital-basics-smart-home
```

On older versions, run `/plugin marketplace add ckamelhar-collab/digital-basics-smart-home` first, then `/plugin install digital-basics-smart-home@digital-basics`.

## What it includes

| Skill | Use it when |
|---|---|
| `ha-automation-writer` | You want a new automation or script, or a change to one you have. |
| `ha-config-checker` | You want YAML checked before saving, or old automations converted to the current syntax. |
| `ha-automation-troubleshooter` | An automation never fires, fires twice, fires after every restart or stops halfway. |
| `ha-template-helper` | You need a Jinja template, a template sensor, or a template that says `unknown`. |
| `ha-energy-automations` | You want to use solar surplus, cheap hours or a battery better without devices switching on and off every minute. |

Skills load on their own when your question matches. You can also name one, for example "use the config checker on this".

## Try these prompts

1. "Write an automation that turns the hallway light on when `binary_sensor.hallway_motion` detects motion after sunset and turns it off 2 minutes after motion stops."
2. "Check this automation and convert it to the new syntax:" followed by your YAML.
3. "My garage door alert never fires. Here is the YAML and the trace." followed by both.
4. "Turn `switch.boiler` on when `sensor.grid_power` shows more than 1.5 kW export for 5 minutes, without it flapping."
5. "Make a template sensor that adds up the power of my three smart plugs and ignores any that are offline."

## The checker

`skills/ha-config-checker/scripts/check_ha_yaml.py` runs on your computer in Claude Code (or anywhere you run Python 3):

```bash
python skills/ha-config-checker/scripts/check_ha_yaml.py my_automation.yaml
```

- **Lint** (needs only PyYAML): old syntax, unquoted `on` / `off` values that YAML turns into true / false (the automation then silently never matches), templates that break when a sensor is unavailable, device triggers, `entity_id` inside `data:`.
- **Deep check** (only if `pip install homeassistant` is done in that Python environment): Home Assistant's own automation, script and template validators, after a control test proves the validator rejects a broken automation and accepts a correct one. If the package is missing, the checker says "Deep check SKIPPED" instead of pretending.
- `--server-check` asks your own Home Assistant to check its whole configuration (see "Data and privacy").

In claude.ai chat without a computer, the skills do the same checks by reading the YAML, and say so.

## Data and privacy

- The plugin collects nothing and sends nothing to its author or to any third party. There is no server behind it.
- Skills and the checker run inside your own Claude session and on your own computer.
- **Optional, only if you set it up yourself:** if you set the environment variables `HA_URL` (for example `http://homeassistant.local:8123`) and `HA_TOKEN` (a long-lived access token from your Home Assistant profile > Security), the skills may make **read-only** calls to **your own** Home Assistant: list entity states, read one entity, read history, read the error log, render a template, and run the configuration check. They do not switch devices unless you ask. Never paste your token into the chat; set it as an environment variable.

## Requirements

- Any Claude plan that supports plugins. Works in Claude Code, Cowork and claude.ai chat (the checker script needs Claude Code or Cowork on your computer).
- For the checker: Python 3 and PyYAML. For the deep check: the `homeassistant` package (Home Assistant 2026.11 needs Python 3.14.2 or newer; it is a large install).
- Examples are tested against Home Assistant 2026.11.

## Learn Home Assistant step by step

The examples here come from the books by Digital Basics Press, which teach Home Assistant from a fresh install to working automations:

- *Home Assistant Smart Home for Beginners* ([Amazon.com](https://www.amazon.com/dp/B0GH15PC62)); also in German ([Amazon.de](https://www.amazon.de/dp/B0HM2594DZ)), Dutch ([Amazon.nl](https://www.amazon.nl/dp/B0HP8SMMPJ)), French ([Amazon.fr](https://www.amazon.fr/dp/B0HP8978C1)), Spanish ([Amazon.es](https://www.amazon.es/dp/B0HP3X89RS)) and Italian ([Amazon.it](https://www.amazon.it/dp/B0HQ1J7WVJ)).
- *Home Assistant Recipes: 40 Working Automations* ([Amazon.com](https://www.amazon.com/dp/B0HFSNGFXZ)).
- Free: the [30-day Home Assistant automation roadmap](https://theskillmillbooks.com/10-homeassistant-smarthome/bonus?utm_source=claude-plugin&utm_medium=readme&utm_campaign=smart-home-helper).

## Support

Questions or a wrong answer from a skill: open an issue on this repository's GitHub page.

## Not affiliated

Home Assistant is a project of the Open Home Foundation. This plugin is an independent project and is not affiliated with or endorsed by Home Assistant, the Open Home Foundation or Anthropic.

## License

MIT. See `LICENSE`.

## For maintainers

`tests/test_plugin.py` checks every example against Home Assistant's validators, checks that the checker catches the mistakes it promises to catch, and renders each Jinja example against fake states. Run it in a Python environment with `homeassistant` installed after each Home Assistant release.
