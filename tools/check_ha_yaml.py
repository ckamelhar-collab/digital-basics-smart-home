#!/usr/bin/env python3
"""check_ha_yaml.py - check Home Assistant automation / script YAML before you paste it in.

Usage:
  python check_ha_yaml.py FILE [FILE ...]      check YAML files (automations.yaml, scripts.yaml, one automation, ...)
  python check_ha_yaml.py -                    read YAML from stdin
  python check_ha_yaml.py --markdown FILE.md   check every ```yaml block in a Markdown file
  python check_ha_yaml.py --server-check       ask YOUR Home Assistant to check its whole configuration
                                               (needs HA_URL and HA_TOKEN environment variables; read-only call)

Two layers:
  1. Lint (needs only PyYAML): old 2023-style syntax, unquoted on/off state values that YAML turns into
     true/false, templates without defaults, entity_id inside data:, device triggers.
  2. Deep check (only if the 'homeassistant' Python package is installed): runs the YAML through
     Home Assistant's own automation, script and template validators, after a control test proves the
     validator rejects a broken automation and accepts a correct one.

Nothing is sent anywhere, except with --server-check, which calls only the HA_URL you set.
Exit code: 0 = no errors, 1 = errors found, 2 = could not run.
"""
import json, os, re, sys

try:
    import yaml
except ImportError:
    print("PyYAML is not installed. Install it with:  python -m pip install pyyaml")
    sys.exit(2)

STATE_KEYS = {"to", "from", "state", "not_from", "not_to"}
YAML_BOOL_WORDS = {"on", "off", "yes", "no", "true", "false", "y", "n"}
HA_TAGS = ["!secret", "!input", "!include", "!include_dir_list", "!include_dir_named",
           "!include_dir_merge_list", "!include_dir_merge_named", "!env_var"]

findings = []  # (level, where, message)


def add(level, where, msg):
    findings.append((level, where, msg))


class HALoader(yaml.SafeLoader):
    pass


def _tag_placeholder(loader, node):
    value = loader.construct_scalar(node) if isinstance(node, yaml.ScalarNode) else "x"
    return f"placeholder_{re.sub(r'[^a-z0-9_]', '_', str(value).lower())}"


for _t in HA_TAGS:
    HALoader.add_constructor(_t, _tag_placeholder)


# ---------- lint on the YAML node tree (keeps quoting information) ----------

def lint_nodes(node, where, parent_key=None, in_triggers=False):
    if isinstance(node, yaml.MappingNode):
        keys = {k.value: v for k, v in node.value if isinstance(k, yaml.ScalarNode)}
        if "platform" in keys and in_triggers:
            add("WARN", where, f"line {node.start_mark.line + 1}: 'platform: {keys['platform'].value}' is the old trigger form; write 'trigger: {keys['platform'].value}'.")
        if "service" in keys:
            add("WARN", where, f"line {keys['service'].start_mark.line + 1}: 'service:' is the old form; write 'action: {keys['service'].value}'.")
        if "data_template" in keys:
            add("WARN", where, f"line {keys['data_template'].start_mark.line + 1}: 'data_template:' is retired; use 'data:' (templates work there).")
        if "data" in keys and isinstance(keys["data"], yaml.MappingNode):
            dkeys = {k.value for k, _ in keys["data"].value if isinstance(k, yaml.ScalarNode)}
            if "entity_id" in dkeys:
                add("INFO", where, f"line {keys['data'].start_mark.line + 1}: entity_id inside data: works, but target: {{entity_id: ...}} is the current form.")
        if in_triggers and keys.get("trigger") is not None and getattr(keys["trigger"], "value", None) == "device":
            add("INFO", where, f"line {node.start_mark.line + 1}: device trigger (device_id) breaks if the device is re-paired; an entity state trigger is sturdier.")
        if in_triggers and getattr(keys.get("trigger"), "value", None) == "state" and "to" in keys \
                and "not_from" not in keys and "from" not in keys:
            add("INFO", where, f"line {node.start_mark.line + 1}: state trigger without not_from: [\"unavailable\", \"unknown\"] can fire after a restart or a dropped connection.")
        for k, v in node.value:
            kname = k.value if isinstance(k, yaml.ScalarNode) else None
            child_in_triggers = in_triggers or kname in ("triggers", "trigger", "wait_for_trigger")
            if kname in STATE_KEYS:
                check_state_value(v, where, kname)
            lint_nodes(v, where, kname, child_in_triggers)
    elif isinstance(node, yaml.SequenceNode):
        for item in node.value:
            lint_nodes(item, where, parent_key, in_triggers)
    elif isinstance(node, yaml.ScalarNode) and isinstance(node.value, str):
        lint_template(node.value, where, node.start_mark.line + 1)


def check_state_value(v, where, key):
    items = v.value if isinstance(v, yaml.SequenceNode) else [v]
    for it in items:
        if isinstance(it, yaml.ScalarNode) and it.style is None and it.value.lower() in YAML_BOOL_WORDS:
            add("ERROR", where, f"line {it.start_mark.line + 1}: {key}: {it.value} is unquoted, so YAML reads it as true/false and it will never match a state. Write {key}: \"{it.value}\".")


def lint_template(s, where, line):
    if "{{" not in s and "{%" not in s:
        return
    if re.search(r"\bstates\.[a-z_]+\.[a-z0-9_]+\.state\b", s):
        add("WARN", where, f"line {line}: states.domain.entity.state errors if the entity does not exist yet; use states('domain.entity').")
    for m in re.finditer(r"\|\s*(float|int)\b(?!\s*\()", s):
        add("WARN", where, f"line {line}: '| {m.group(1)}' without a default fails when the sensor is unavailable; write '| {m.group(1)}(0)' (or a sensible default).")
    for m in re.finditer(r"\b(float|int)\(\s*states\(", s):
        add("WARN", where, f"line {line}: {m.group(1)}(states(...)) without a default fails when the sensor is unavailable; use states(...) | {m.group(1)}(0).")


# ---------- classify ----------

def is_automation(d):
    return isinstance(d, dict) and ("triggers" in d or "trigger" in d) and ("actions" in d or "action" in d)


def is_script(d):
    return isinstance(d, dict) and "sequence" in d


def split_items(data, where):
    """Return a list of (kind, label, dict)."""
    out = []
    if isinstance(data, dict) and "blueprint" in data:
        add("INFO", where, "blueprint file: lint only (the deep check needs real inputs).")
        return out
    if is_automation(data):
        out.append(("automation", data.get("alias", "automation"), data))
        lint_top_level(data, where)
    elif is_script(data):
        out.append(("script", data.get("alias", "script"), data))
    elif isinstance(data, list):
        for i, d in enumerate(data):
            if is_automation(d):
                out.append(("automation", d.get("alias", f"item {i + 1}"), d)); lint_top_level(d, where)
            elif is_script(d):
                out.append(("script", d.get("alias", f"item {i + 1}"), d))
            else:
                add("WARN", where, f"item {i + 1} is neither an automation (triggers + actions) nor a script (sequence).")
    elif isinstance(data, dict) and data and all(is_script(v) for v in data.values()):
        for name, d in data.items():
            out.append(("script", name, d))
    elif isinstance(data, dict) and "automation" in data and isinstance(data["automation"], list):
        return split_items(data["automation"], where)
    else:
        add("INFO", where, "not recognised as an automation or script; only the lint ran.")
    return out


def lint_top_level(d, where):
    label = d.get("alias", "automation")
    for old, new in (("trigger", "triggers"), ("condition", "conditions"), ("action", "actions")):
        if old in d:
            add("WARN", where, f"'{label}': top-level '{old}:' is the old form; write '{new}:'.")
    if "mode" not in d:
        add("INFO", where, f"'{label}': no mode set, so it is 'single' (a second start while running is dropped).")


# ---------- deep check with Home Assistant's own validators ----------

def collect_templates(obj, acc):
    if isinstance(obj, str):
        if "{{" in obj or "{%" in obj:
            acc.append(obj)
    elif isinstance(obj, dict):
        for v in obj.values():
            collect_templates(v, acc)
    elif isinstance(obj, list):
        for v in obj:
            collect_templates(v, acc)


async def deep_check(items):
    import asyncio, tempfile, logging
    logging.disable(logging.WARNING)
    from homeassistant.core import HomeAssistant
    from homeassistant import loader
    from homeassistant.helpers import trigger, condition, template
    from homeassistant.components.automation.config import async_validate_config_item
    from homeassistant.components.script import config as script_config
    from homeassistant.const import __version__ as ha_version

    cfg = tempfile.mkdtemp(prefix="ha_check_")
    hass = HomeAssistant(cfg)
    hass.config.config_dir = cfg
    loader.async_setup(hass)
    for m in (trigger, condition, template):
        r = m.async_setup(hass)
        if asyncio.iscoroutine(r):
            await r

    bad = {"alias": "c", "triggers": [{"trigger": "state", "entity_id": "light.x", "to_state_typo": "on"}],
           "actions": [{"action": "light.turn_on"}]}
    good = {"alias": "c2", "triggers": [{"trigger": "state", "entity_id": "light.x", "to": "on"}],
            "actions": [{"action": "light.turn_on", "target": {"entity_id": "light.x"}}]}
    try:
        await async_validate_config_item(hass, "bad", bad)
        print("DEEP CHECK NOT TRUSTED: the control broken automation was accepted."); return None
    except Exception:
        pass
    try:
        await async_validate_config_item(hass, "good", good)
    except Exception as e:
        print("DEEP CHECK NOT TRUSTED: the control correct automation was rejected:", str(e)[:200]); return None

    ok = 0
    for where, kind, label, d in items:
        try:
            if kind == "automation":
                await async_validate_config_item(hass, str(label), d)
            else:
                script_config.SCRIPT_ENTITY_SCHEMA(d)
            ok += 1
        except Exception as e:
            add("ERROR", where, f"'{label}': Home Assistant {ha_version} rejects this {kind}: {' '.join(str(e).split())[:400]}")
            continue
        temps = []
        collect_templates(d, temps)
        for t in temps:
            try:
                template.Template(t, hass).ensure_valid()
            except Exception as e:
                add("ERROR", where, f"'{label}': template does not compile: {t.strip()[:80]} ({' '.join(str(e).split())[:200]})")
    return ha_version, ok


# ---------- inputs ----------

def yaml_blocks_from_markdown(text):
    return [m.group(1) for m in re.finditer(r"```ya?ml\n(.*?)```", text, flags=re.S)]


def server_check():
    import urllib.request
    url, token = os.environ.get("HA_URL"), os.environ.get("HA_TOKEN")
    if not url or not token:
        print("Set HA_URL (for example http://homeassistant.local:8123) and HA_TOKEN (a long-lived access token) first.")
        return 2
    req = urllib.request.Request(url.rstrip("/") + "/api/config/core/check_config", method="POST",
                                 headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"}, data=b"{}")
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            res = json.load(r)
    except Exception as e:
        print("Server check failed:", e); return 2
    print("Home Assistant says:", res.get("result"))
    if res.get("errors"):
        print("Errors:\n" + str(res["errors"]))
    if res.get("warnings"):
        print("Warnings:\n" + str(res["warnings"]))
    return 0 if res.get("result") == "valid" else 1


def main(argv):
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__); return 0
    if argv[0] == "--server-check":
        return server_check()
    sources = []
    if argv[0] == "--markdown":
        for p in argv[1:]:
            for i, b in enumerate(yaml_blocks_from_markdown(open(p, encoding="utf8").read())):
                sources.append((f"{os.path.basename(p)} block {i + 1}", b))
    else:
        for p in argv:
            sources.append(("stdin" if p == "-" else p, sys.stdin.read() if p == "-" else open(p, encoding="utf8").read()))

    items = []
    for where, text in sources:
        try:
            node = yaml.compose(text, Loader=HALoader)
            data = yaml.load(text, Loader=HALoader)
        except yaml.YAMLError as e:
            add("ERROR", where, f"not valid YAML: {' '.join(str(e).split())[:300]}")
            continue
        if node is not None:
            lint_nodes(node, where)
        for kind, label, d in split_items(data, where):
            items.append((where, kind, label, d))

    deep = None
    try:
        import homeassistant  # noqa: F401
        have_ha = True
    except ImportError:
        have_ha = False
    if have_ha and items:
        import asyncio
        try:
            deep = asyncio.run(deep_check(items))
        except Exception as e:
            print("Deep check could not run:", " ".join(str(e).split())[:300])

    for level in ("ERROR", "WARN", "INFO"):
        for lv, where, msg in findings:
            if lv == level:
                print(f"{lv:5} [{where}] {msg}")
    errors = sum(1 for f in findings if f[0] == "ERROR")
    warns = sum(1 for f in findings if f[0] == "WARN")
    print(f"\nChecked {len(sources)} source(s), {len(items)} automation/script item(s): {errors} error(s), {warns} warning(s).")
    if deep:
        print(f"Deep check: Home Assistant {deep[0]} validators accepted {deep[1]} of {len(items)} item(s) (control test passed).")
    elif not have_ha:
        print("Deep check SKIPPED: the 'homeassistant' Python package is not installed. Only the lint ran.")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
