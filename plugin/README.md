# Smart Home Helper by Digital Basics

A Claude plugin for people who run [Home Assistant](https://www.home-assistant.io/). It writes automations, scripts and templates in the **current** YAML syntax, checks YAML before you paste it in, finds out why an automation does not fire, and builds energy automations for solar panels, home batteries and dynamic tariffs.

Most automation examples online, and most AI answers, still use the syntax Home Assistant replaced in 2024 (`platform:`, `service:`, singular `trigger:` / `action:`). This plugin writes the current form, and every example in it is tested against Home Assistant's own validators.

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

## How it checks YAML

The skills check YAML by reading it against a checklist of the mistakes that most often break automations: old syntax, unquoted `on` / `off` values that YAML turns into true / false (the automation then silently never matches), templates that break when a sensor is unavailable, missing `not_from` on alert triggers, device triggers, and `entity_id` inside `data:`. They say that the check was done by reading, and tell you how to let Home Assistant confirm it (the automation editor's Save, or Developer tools > YAML > Check configuration).

The plugin has no scripts. For maintainers and anyone who wants a deeper check, the repository also holds a separate checker that runs YAML through Home Assistant's own validators (`tools/` in the repository; it is not part of the plugin).

## Data and privacy

- The plugin collects nothing and sends nothing to its author or to any third party. There is no server behind it.
- It contains only instructions (skills) for Claude: no scripts, no network calls, no access to your Home Assistant. You copy entity IDs, YAML, traces and log lines from Home Assistant into the chat yourself.
- It never asks for passwords or access tokens.

## Requirements

- Any Claude plan that supports plugins. Works in Claude Code, Cowork and claude.ai chat.
- Examples are tested against Home Assistant 2026.11.

## Learn Home Assistant step by step

The examples here come from the books by Digital Basics Press, which teach Home Assistant from a fresh install to working automations:

<!-- books:start -->
- *Home Assistant Smart Home for Beginners* ([Amazon.com](https://www.amazon.com/dp/B0GH15PC62?maas=maas_adg_403BD636DB2D1ED2337171EE3FE44F02_afap_abs&ref_=aa_maas&tag=maas)); also in German ([Amazon.de](https://www.amazon.de/dp/B0HM2594DZ)), Dutch ([Amazon.nl](https://www.amazon.nl/dp/B0HP8SMMPJ)), French ([Amazon.fr](https://www.amazon.fr/dp/B0HP8978C1)), Spanish ([Amazon.es](https://www.amazon.es/dp/B0HP3X89RS)), Italian ([Amazon.it](https://www.amazon.it/dp/B0HQ1J7WVJ)), Danish ([Amazon.de](https://www.amazon.de/dp/B0HSNRW8JB)), Norwegian ([Amazon.de](https://www.amazon.de/dp/B0HSPM2612)), Swedish paperback ([Amazon.se](https://www.amazon.se/dp/B0HRSM3HDQ)) and Polish paperback ([Amazon.pl](https://www.amazon.pl/dp/B0HQY1DXRC)).
- *Home Assistant Recipes: 40 Working Automations* ([Amazon.com](https://www.amazon.com/dp/B0HFSNGFXZ?maas=maas_adg_54B545C440D1764E08E582AAD1C92EAF_afap_abs&ref_=aa_maas&tag=maas)); also in German ([Amazon.de](https://www.amazon.de/dp/B0HBRPRKLT)) and Dutch ([Amazon.nl](https://www.amazon.nl/dp/B0HRS4Z1YV)).
<!-- books:end -->
- Free: a printable [Smart Home setup audit sheet](https://theskillmillbooks.com/bonus/home-assistant-smart-home/?utm_source=claude-plugin&utm_medium=readme&utm_campaign=smart-home-helper).

## Support

Questions or a wrong answer from a skill: open an issue on this repository's GitHub page.

## Not affiliated

Home Assistant is a project of the Open Home Foundation. This plugin is an independent project and is not affiliated with or endorsed by Home Assistant, the Open Home Foundation or Anthropic.

## License

MIT. See `LICENSE`.

## For maintainers

The repository's `tests/test_plugin.py` checks every example in the skills against Home Assistant's validators and renders each Jinja example against fake states. Run it in a Python environment with `homeassistant` installed after each Home Assistant release.
