"""Maintainer tests (not used by the plugin at run time).

Run with a Python environment that has the 'homeassistant' package installed:
    python tests/test_plugin.py
Checks: (1) every YAML example in the skills is accepted by Home Assistant's validators;
(2) the checker catches the mistakes it promises to catch; (3) every Jinja example renders
to the expected value against fake states, including with a sensor unavailable;
(4) the template-entity YAML examples pass the template integration's own schema.
"""
import asyncio, os, re, subprocess, sys, tempfile, textwrap

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHECKER = os.path.join(ROOT, "tools", "check_ha_yaml.py")
failures = []


def check(name, cond, detail=""):
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else f"  -> {detail}"))
    if not cond:
        failures.append(name)


def run_checker(*args, stdin=None):
    p = subprocess.run([sys.executable, CHECKER, *args], input=stdin, capture_output=True, text=True, timeout=300)
    return p.returncode, p.stdout + p.stderr


# 1. every example is valid
md = [os.path.join(ROOT, "plugin", "skills", s) for s in (
    "ha-automation-writer/references/syntax.md", "ha-energy-automations/SKILL.md", "ha-template-helper/SKILL.md")]
code, out = run_checker("--markdown", *md)
check("all examples accepted by HA validators", code == 0 and "accepted 9 of 9" in out and "control test passed" in out, out[-600:])
check("examples contain no WARN", "WARN " not in out, out)

# 2. the checker bites
bad_cases = {
    "unquoted on": ("alias: a\ntriggers:\n  - trigger: state\n    entity_id: light.x\n    to: on\nactions:\n  - action: light.turn_off\n    target:\n      entity_id: light.y\n", "ERROR", "is unquoted"),
    "old syntax": ("alias: a\ntrigger:\n  - platform: state\n    entity_id: light.x\n    to: 'on'\naction:\n  - service: light.turn_off\n    data:\n      entity_id: light.y\n", "WARN", "old trigger form"),
    "float without default": ("alias: a\ntriggers:\n  - trigger: template\n    value_template: \"{{ states('sensor.t') | float > 3 }}\"\nactions:\n  - action: light.turn_off\n    target:\n      entity_id: light.y\n", "WARN", "without a default"),
    "misspelled key": ("alias: a\ntriggers:\n  - trigger: state\n    entity-id: light.x\n    to: 'on'\nactions:\n  - action: light.turn_off\n", "ERROR", "rejects this automation"),
    "broken template": ("alias: a\ntriggers:\n  - trigger: time\n    at: '07:00:00'\nactions:\n  - action: notify.notify\n    data:\n      message: \"{{ states('sensor.t') \"\n", "ERROR", "rejects this automation"),
    "bad yaml": ("alias: a\n triggers:\n- x: [\n", "ERROR", "not valid YAML"),
}
for name, (text, level, needle) in bad_cases.items():
    code, out = run_checker("-", stdin=text)
    hit = any(line.startswith(level) and needle in line for line in out.splitlines())
    check(f"checker catches: {name}", hit and (code == 1 or level != "ERROR"), out[-500:])

code, out = run_checker("-", stdin="alias: s\nsequence:\n  - action: light.turn_on\n    target:\n      entity_id: light.x\n")
check("checker accepts a valid script", code == 0 and "accepted 1 of 1" in out, out)
code, out = run_checker("-", stdin="alias: a\ntriggers:\n  - trigger: state\n    entity_id: light.x\n    to: !secret on_state\nactions:\n  - action: light.turn_off\n    target:\n      entity_id: light.y\n")
check("checker tolerates !secret", "not valid YAML" not in out, out)


# 3 + 4. render templates against fake states
async def templates():
    from homeassistant.core import HomeAssistant
    from homeassistant import loader
    from homeassistant.helpers import template
    import homeassistant.util.dt as dt_util
    import yaml
    hass = HomeAssistant(tempfile.mkdtemp())
    loader.async_setup(hass)
    r = template.async_setup(hass) if hasattr(template, "async_setup") else None
    if asyncio.iscoroutine(r):
        await r
    s = hass.states.async_set
    s("light.a", "on"); s("light.b", "off"); s("light.c", "on")
    s("sensor.plug_tv_power", "40.5"); s("sensor.plug_desk_power", "unavailable"); s("sensor.plug_fridge_power", "60")
    s("binary_sensor.front_door", "off")
    s("person.alex", "home"); s("person.sam", "not_home")
    s("sensor.electricity_price", "0.10", {"prices": [{"start": f"h{i}", "price": p} for i, p in enumerate([0.30, 0.10, 0.05, 0.20, 0.12, 0.25])]})

    def render(t):
        return template.Template(t, hass).async_render(parse_result=False).strip()

    th = open(os.path.join(ROOT, "plugin", "skills", "ha-template-helper", "SKILL.md"), encoding="utf8").read()
    jinja = re.findall(r"```jinja\n(.*?)```", th, flags=re.S)
    check("3 jinja examples found", len(jinja) == 3, len(jinja))
    check("lights on count = 2", render(jinja[0]) == "2", render(jinja[0]))
    check("plug total skips unavailable = 100.5", render(jinja[1]) == "100.5", render(jinja[1]))
    v = render(jinja[2])
    check("minutes since door changed renders a number", re.fullmatch(r"-?\d+(\.0)?", v) is not None, v)

    blocks = [yaml.safe_load(b) for b in re.findall(r"```yaml\n(.*?)```", th, flags=re.S)]
    en = open(os.path.join(ROOT, "plugin", "skills", "ha-energy-automations", "SKILL.md"), encoding="utf8").read()
    blocks += [yaml.safe_load(b) for b in re.findall(r"```yaml\n(.*?)```", en, flags=re.S) if b.startswith("template:")]
    from homeassistant.components.template import config as tconfig
    for i, b in enumerate(blocks):
        if "template" not in b:
            continue
        try:
            await tconfig.async_validate_config(hass, b)
            check(f"template config block {i + 1} passes template schema", True)
        except Exception as e:
            check(f"template config block {i + 1} passes template schema", False, str(e)[:300])
        for ent in (b["template"][0].get("sensor") or []) + (b["template"][0].get("binary_sensor") or []):
            for key in ("state", "availability"):
                if key in ent:
                    out = render(ent[key])
                    print(f"     {ent['name']} {key} -> {out}")
                    check(f"'{ent['name']}' {key} renders", out not in ("", "None"), out)

    # cheapest hours: current price 0.10; 4 cheapest = 0.05, 0.10, 0.12, 0.20 -> on
    cheap = [b for b in blocks if "template" in b and b["template"][0].get("binary_sensor", [{}])[0].get("name") == "Cheap power now"]
    check("cheap power on at 0.10", cheap and render(cheap[0]["template"][0]["binary_sensor"][0]["state"]) == "True")
    s("sensor.electricity_price", "0.25", {"prices": state_prices(hass)})
    check("cheap power off at 0.25", cheap and render(cheap[0]["template"][0]["binary_sensor"][0]["state"]) == "False")
    s("sensor.electricity_price", "unavailable", {})
    check("cheap power off when price unavailable", cheap and render(cheap[0]["template"][0]["binary_sensor"][0]["state"]) == "false")
    s("person.alex", "not_home")
    anyone = [e for b in blocks if "template" in b for e in (b["template"][1].get("binary_sensor") or [] if len(b["template"]) > 1 else [])]
    check("anyone home false when nobody home", anyone and render(anyone[0]["state"]) == "False")


def state_prices(hass):
    return hass.states.get("sensor.electricity_price").attributes["prices"]


asyncio.run(templates())
print(f"\n{len(failures)} failure(s)")
sys.exit(1 if failures else 0)
