---
name: ha-energy-automations
description: Use when someone wants Home Assistant to use solar power, a home battery, an EV charger, a heat pump or a dynamic (hourly or 15-minute) electricity tariff better, for example "turn on the boiler when the panels export more than 2 kW", "charge the car in the cheapest hours", "stop the battery from discharging into the grid", "warn me when the price is negative", or questions about the Energy dashboard. Writes automations that do not flap on and off when a cloud passes.
---

# Energy automations: solar surplus, batteries, cheap hours

## First, learn their setup

Ask (the person can copy each of these from Developer tools > States):

1. **The grid power sensor and its sign.** Most meters (P1 / DSMR readers, Shelly EM, inverter integrations) report import as positive and export as negative, but some report the opposite or use two separate sensors (power consumed and power produced). Get the entity ID and confirm the sign by asking what it shows at midday with the sun out. Never assume.
2. **Units**: W or kW (a threshold of 1500 on a kW sensor never triggers).
3. **The price sensor, if any**: the integration (Nord Pool, ENTSO-e, Tibber, Frank Energie, Octopus, EnergyZero and others) decides the entity and attribute names. Ask for the price sensor's attributes from Developer tools > States; do not guess attribute names such as `today` or `raw_today`.
4. **What they control**: a smart plug, a relay on a boiler, a heat pump climate entity, an EV charger integration, a battery inverter. Check whether the device may be switched often (compressors and some inverters must not be cycled every few minutes).

## Rules that keep energy automations sane

- **Hysteresis**: turn on at one threshold and off at a clearly lower one, each with a `for:` of several minutes. A single threshold makes the device flap every time a cloud passes.
- **Minimum run time** for anything with a compressor or a heating element: once on, keep it on for at least 10 to 15 minutes unless the user says otherwise.
- **Night and failure safety**: when the grid sensor goes `unavailable`, do nothing (use `not_from` / `not_to`), and never turn on a large load because a sensor dropped to 0.
- **Batteries and chargers**: follow the device's own integration options first (many have a solar or eco mode). Only automate what the integration cannot do, and never write automations that override a battery's own protection limits.
- **Money claims**: do not promise savings. Say what the automation does; the person's tariff and taxes decide what it is worth.

## Solar surplus with hysteresis (import positive, export negative, in W)

```yaml
alias: Boiler on solar surplus
description: Turns the boiler on when exporting more than 1.5 kW for 5 minutes, and off when importing for 5 minutes.
mode: single
triggers:
  - trigger: numeric_state
    entity_id: sensor.grid_power
    below: -1500
    for: "00:05:00"
    id: surplus
  - trigger: numeric_state
    entity_id: sensor.grid_power
    above: 200
    for: "00:05:00"
    id: importing
conditions: []
actions:
  - choose:
      - conditions:
          - condition: trigger
            id: surplus
          - condition: state
            entity_id: switch.boiler
            state: "off"
        sequence:
          - action: switch.turn_on
            target:
              entity_id: switch.boiler
      - conditions:
          - condition: trigger
            id: importing
          - condition: state
            entity_id: switch.boiler
            state: "on"
            for: "00:15:00"
        sequence:
          - action: switch.turn_off
            target:
              entity_id: switch.boiler
```

The `for: "00:15:00"` on the off branch is the minimum run time. With the boiler drawing 2 kW, turning it on removes the surplus, so the off threshold must be import, not "surplus gone"; otherwise it switches off at once.

## Cheapest hours from a price sensor

Price integrations differ, so build this in two steps:

1. A template binary sensor that is `on` during the cheap period, written against the person's real attributes. Example for a sensor whose attribute `prices` is a list of `{start, price}` items for today (check the real shape first):

```yaml
template:
  - binary_sensor:
      - name: "Cheap power now"
        unique_id: cheap_power_now
        state: >-
          {% set prices = state_attr('sensor.electricity_price', 'prices') or [] %}
          {% set cheapest = prices | sort(attribute='price') | map(attribute='price') | list %}
          {% if cheapest | count >= 4 %}
            {{ states('sensor.electricity_price') | float(999) <= cheapest[3] }}
          {% else %}
            false
          {% endif %}
```

   This is `on` while the current price is among the 4 cheapest slots of the day (with 15-minute prices that is one hour, with hourly prices four hours: say which). Test it in Developer tools > Template before saving.

2. An automation that starts and stops the load on that sensor, with the same hysteresis and minimum run rules:

```yaml
alias: Dishwasher in cheap hours
description: Starts the dishwasher plug when power is cheap, only if it was set ready.
mode: single
triggers:
  - trigger: state
    entity_id: binary_sensor.cheap_power_now
    to: "on"
    not_from:
      - "unavailable"
      - "unknown"
conditions:
  - condition: state
    entity_id: input_boolean.dishwasher_ready
    state: "on"
actions:
  - action: switch.turn_on
    target:
      entity_id: switch.dishwasher_plug
  - action: input_boolean.turn_off
    target:
      entity_id: input_boolean.dishwasher_ready
```

## Negative price warning

```yaml
alias: Negative price warning
description: Tells the household when the price goes below zero.
mode: single
triggers:
  - trigger: numeric_state
    entity_id: sensor.electricity_price
    below: 0
conditions: []
actions:
  - action: notify.notify
    data:
      message: "Power price is negative now ({{ states('sensor.electricity_price') }}). A good time to run big loads."
```

With fixed feed-in tariffs or the end of net metering (for example the end of "salderen" in the Netherlands in 2027), exporting at a negative price can cost money; mention that their inverter or battery may have a setting to limit export.

## Energy dashboard checks

For a sensor to be selectable in Settings > Dashboards > Energy it needs `device_class: energy`, a unit of Wh or kWh, and `state_class: total` or `total_increasing`. Power (W) sensors cannot be added directly; create an Integral helper (Settings > Devices & services > Helpers > Create helper > Integral sensor, method left Riemann sum) to turn W into kWh.

Answer in the language the person writes in; entity IDs and YAML keys stay in English.
