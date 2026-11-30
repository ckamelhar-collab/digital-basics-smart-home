---
name: ha-template-helper
description: Use when someone needs a Home Assistant Jinja template written, explained or fixed, for example "make a sensor that adds up the power of these plugs", "show how many lights are on", "only run this if the price is below the daily average", "why does my template say unknown", or a template sensor, template condition, notification message or value_template. Writes templates that survive unavailable sensors and restarts.
---

# Home Assistant templates that do not break

Templates are Jinja2 with Home Assistant's own functions. Ask the person to test every template in Developer tools > Template before using it: paste it into the left pane, and the right pane shows the result with their real entities, or the error. Ask them to paste that result back if it is not what they expected.

## Rules that prevent most template bugs

1. **Read states with functions, never `states.x.y.state`**: `states('sensor.x')`, `state_attr('climate.x', 'current_temperature')`, `is_state('light.x', 'on')`, `has_value('sensor.x')` (false for `unavailable` / `unknown`).
2. **States are always strings.** Convert with a default: `states('sensor.power') | float(0)`. Without a default the template errors as soon as the sensor is unavailable. Pick a default that cannot cause a wrong action (for a "too cold" check, a warm default).
3. **Guard template sensors with `availability:`** so they show unavailable instead of a false 0 when an input is missing.
4. **Use `this`** inside a template entity to read its own previous state, and `trigger` inside automations (`trigger.to_state.state`, `trigger.entity_id`, `trigger.id`).
5. **Time**: `now()`, `today_at('22:00')`, `as_timestamp(...)`, `as_datetime(...)`, `relative_time(...)`. Compare datetimes with datetimes, not with strings.
6. **Groups of entities**: `area_entities('kitchen')`, `label_entities('night_lights')`, `floor_areas('upstairs')`, `expand('group.x')`, and filters `select('is_state', 'on')`, `map('states')`, `select('has_value')`.

## Common requests

Lights on, counted:

```jinja
{{ states.light | selectattr('state', 'eq', 'on') | list | count }}
```

(`states.light` as a whole domain is fine; it is single entities through `states.light.kitchen.state` that break.)

Total power of several plugs, ignoring any that are offline:

```jinja
{{ ['sensor.plug_tv_power', 'sensor.plug_desk_power', 'sensor.plug_fridge_power']
   | select('has_value') | map('states') | map('float', 0) | sum | round(1) }}
```

Minutes since a door last changed:

```jinja
{{ ((now() - states.binary_sensor.front_door.last_changed).total_seconds() / 60) | round(0) }}
```

(Here `states.binary_sensor.front_door` is needed for `last_changed`; wrap it as `{% if has_value('binary_sensor.front_door') %}...{% endif %}` if the entity may be missing.)

## Template sensors (YAML in configuration.yaml)

Many people now create these in the UI: Settings > Devices & services > Helpers > Create helper > Template > Template sensor. The YAML form:

```yaml
template:
  - sensor:
      - name: "Plugs total power"
        unique_id: plugs_total_power
        unit_of_measurement: "W"
        device_class: power
        state_class: measurement
        state: >-
          {{ ['sensor.plug_tv_power', 'sensor.plug_desk_power']
             | select('has_value') | map('states') | map('float', 0) | sum | round(1) }}
        availability: >-
          {{ ['sensor.plug_tv_power', 'sensor.plug_desk_power'] | select('has_value') | list | count > 0 }}
  - binary_sensor:
      - name: "Anyone home"
        unique_id: anyone_home
        device_class: occupancy
        state: "{{ states.person | selectattr('state', 'eq', 'home') | list | count > 0 }}"
```

- `unique_id` lets the person rename it and change its settings in the UI.
- `state_class: measurement` plus a `device_class` and unit is what the Energy dashboard and long-term statistics need. Energy totals (kWh) use `device_class: energy` with `state_class: total_increasing`.
- After editing YAML: Developer tools > YAML > Template entities (reload).

## When a template says `unknown` or `unavailable`

- `unknown`: the entity ID is wrong (check spelling in Developer tools > States), or the entity has not reported since the restart.
- `unavailable` on a template sensor: its `availability` template is false, or the state template raised an error (look in Settings > System > Logs for "TemplateError").
- `None` in a message: `state_attr` returned nothing because the attribute name is wrong; the States page lists the real attribute names.

Answer in the language the person writes in; function names and entity IDs stay in English.
