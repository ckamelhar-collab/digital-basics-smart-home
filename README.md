# Smart Home Helper by Digital Basics

A Claude plugin that writes, checks and fixes [Home Assistant](https://www.home-assistant.io/) automations, scripts and templates in the current YAML syntax, finds out why an automation does not fire, and builds energy automations for solar panels, batteries and dynamic tariffs.

**Full description, example prompts and privacy notes: [plugin/README.md](plugin/README.md).**

## Install

In Claude Code (2.1.275 or later):

```
/plugin install digital-basics-smart-home --marketplace ckamelhar-collab/digital-basics-smart-home
```

On older versions, run `/plugin marketplace add ckamelhar-collab/digital-basics-smart-home` first, then `/plugin install digital-basics-smart-home@digital-basics`.

## What is in this repository

| Folder | What it is |
|---|---|
| `plugin/` | The plugin itself: five skills, Markdown only, no scripts. |
| `tools/` | A YAML checker that runs automations and scripts through Home Assistant's own validators when the `homeassistant` Python package is installed. Not part of the plugin. |
| `books.json` | The book list shown in the plugin README; `python tools/render_books.py` writes it into `plugin/README.md`. |
| `tests/` | Checks every example in the skills against Home Assistant's validators and renders each template against fake states. |

## Support

Open an issue on this repository.

## License

MIT. See `LICENSE`. Home Assistant is a project of the Open Home Foundation; this project is not affiliated with or endorsed by Home Assistant, the Open Home Foundation or Anthropic.
