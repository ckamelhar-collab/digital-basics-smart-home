# Current Home Assistant automation syntax

Every example in this file was run through Home Assistant 2026.11's own automation and script validators (see the plugin README). Entity IDs are examples: replace them with the person's real ones.

## Old form versus current form

| Old (still loads, do not write it) | Current |
|---|---|
| `trigger:` | `triggers:` |
| `- platform: state` | `- trigger: state` |
| `condition:` (top level) | `conditions:` |
| `action:` (top level) | `actions:` |
| `- service: light.turn_on` | `- action: light.turn_on` |
| `data: {entity_id: light.x}` | `target: {entity_id: light.x}` |
| `data_template:` | `data:` (templates work in `data`) |

Inside a `wait_for_trigger:` the same rule applies: `- trigger: state`.

## Skeleton

```yaml
alias: Hallway light on motion after sunset
description: Turns the hallway light on for motion after sunset and off two minutes after motion stops.
mode: restart
triggers:
  - trigger: state
    entity_id: binary_sensor.hallway_motion
    to: "on"
    not_from:
      - "unavailable"
      - "unknown"
conditions:
  - condition: sun
    after: sunset
    after_offset: "-00:30:00"
    before: sunrise
actions:
  - action: light.turn_on
    target:
      entity_id: light.hallway
    data:
      brightness_pct: 60
  - wait_for_trigger:
      - trigger: state
        entity_id: binary_sensor.hallway_motion
        to: "off"
        for: "00:02:00"
  - action: light.turn_off
    target:
      entity_id: light.hallway
```

The sun condition uses `after: sunset` together with `before: sunrise`: Home Assistant treats exactly that pair as "the whole night" (an OR across midnight). `after: sunset` on its own is false from midnight until sunset, because it compares with today's sunset.

`mode: restart` means new motion restarts the run, so the light stays on while someone is moving. Other modes: `single` (default; a second start while running is dropped with a warning in the log), `queued`, `parallel` (both take `max:`).

## Triggers

```yaml
alias: Trigger examples
description: One automation showing the common trigger types, each with an id.
mode: queued
triggers:
  - trigger: state
    entity_id: cover.garage_door
    to: "open"
    for:
      minutes: 10
    id: garage_open_long
  - trigger: numeric_state
    entity_id: sensor.living_room_temperature
    above: 26
    for: "00:05:00"
    id: too_warm
  - trigger: time
    at: "07:00:00"
    id: morning
  - trigger: sun
    event: sunset
    offset: "-00:15:00"
    id: before_sunset
  - trigger: homeassistant
    event: start
    id: ha_started
  - trigger: time_pattern
    minutes: "/15"
    id: every_15_min
  - trigger: zone
    entity_id: person.alex
    zone: zone.home
    event: enter
    id: alex_home
  - trigger: template
    value_template: "{{ states('sensor.washer_power') | float(0) < 3 }}"
    for: "00:03:00"
    id: washer_done
actions:
  - choose:
      - conditions:
          - condition: trigger
            id: garage_open_long
        sequence:
          - action: notify.notify
            data:
              message: "The garage door has been open for 10 minutes."
      - conditions:
          - condition: trigger
            id: washer_done
        sequence:
          - action: notify.notify
            data:
              message: "The washing machine is done."
    default: []
```

What people get wrong about triggers:

- A **state** trigger fires on a change, never because something already is in that state. With no `to` / `from`, it also fires when only an attribute changes; set `to: null` to get every state change but no attribute changes.
- A **numeric_state** trigger fires only when the value crosses the threshold. If the room is already 27 degrees when the automation is saved, nothing happens until it drops below 26 and rises again.
- `for:` restarts every time the state changes, even to the same value through `unavailable`.
- **time** triggers use the Home Assistant server's time zone (Settings > System > General).
- `notify.notify` sends to the default notifier. For a phone with the companion app it is `notify.mobile_app_<device_name>`.

## Conditions

```yaml
alias: Condition examples
description: Weekday mornings, someone home, and not on holiday.
mode: single
triggers:
  - trigger: time
    at: "06:45:00"
conditions:
  - condition: time
    weekday:
      - mon
      - tue
      - wed
      - thu
      - fri
  - condition: state
    entity_id: input_boolean.holiday_mode
    state: "off"
  - condition: or
    conditions:
      - condition: state
        entity_id: person.alex
        state: "home"
      - condition: state
        entity_id: person.sam
        state: "home"
  - condition: template
    value_template: "{{ states('sensor.outdoor_temperature') | float(10) < 5 }}"
actions:
  - action: climate.set_temperature
    target:
      entity_id: climate.living_room
    data:
      temperature: 21
```

Conditions in the list are AND-ed. Use `condition: or` / `condition: not` for anything else. The shorthand `- "{{ template }}"` also works as a template condition.

## Actions: building blocks

```yaml
alias: Action building blocks
description: if/then, repeat, delay, wait with timeout, stop, parallel, continue_on_error.
mode: single
triggers:
  - trigger: state
    entity_id: binary_sensor.front_door
    to: "on"
actions:
  - if:
      - condition: state
        entity_id: alarm_control_panel.home
        state: "armed_away"
    then:
      - action: notify.notify
        data:
          title: "Front door"
          message: "The front door opened while the alarm is armed."
      - stop: "Alarm case handled"
    else:
      - action: light.turn_on
        target:
          area_id: entrance
  - delay:
      seconds: 30
  - wait_template: "{{ is_state('binary_sensor.front_door', 'off') }}"
    timeout: "00:05:00"
    continue_on_timeout: true
  - if:
      - condition: template
        value_template: "{{ not wait.completed }}"
    then:
      - repeat:
          count: 3
          sequence:
            - action: notify.notify
              data:
                message: "The front door is still open."
            - delay:
                minutes: 1
  - parallel:
      - action: light.turn_off
        target:
          area_id: entrance
      - action: media_player.media_pause
        target:
          entity_id: media_player.living_room
        continue_on_error: true
```

- `wait.completed` is true when a `wait_template` finished in time (for `wait_for_trigger` use `wait.trigger`, which is `none` after a timeout).
- `continue_on_error: true` keeps the run going if that one action fails (for example a speaker that is offline).
- `stop:` ends the run cleanly; add `error: true` to mark it as failed in the trace.

## Using the trigger's data

```yaml
alias: Low battery report
description: Notifies which sensor's battery dropped below 15 percent.
mode: queued
triggers:
  - trigger: numeric_state
    entity_id:
      - sensor.front_door_battery
      - sensor.hallway_motion_battery
    below: 15
actions:
  - action: notify.notify
    data:
      message: >-
        {{ state_attr(trigger.entity_id, 'friendly_name') or trigger.entity_id }}
        is at {{ trigger.to_state.state }}%.
```

## Scripts

A script is an action list you can call from anywhere (dashboard button, other automations, voice).

```yaml
alias: Good night
description: Turns everything off and locks up, with an optional delay.
mode: single
fields:
  delay_minutes:
    description: Minutes to wait before turning lights off
    default: 0
    selector:
      number:
        min: 0
        max: 30
sequence:
  - delay:
      minutes: "{{ delay_minutes | int(0) }}"
  - action: light.turn_off
    target:
      floor_id: upstairs
  - action: lock.lock
    target:
      entity_id: lock.front_door
```

Call it with `action: script.good_night` and `data: {delay_minutes: 5}`, or `action: script.turn_on` with `target: {entity_id: script.good_night}` to start it without waiting for it to finish.

## Blueprint input (when the person wants to reuse one automation many times)

Inside a blueprint, `!input name` replaces a value. Only write a blueprint when they ask for one or need the same logic for several rooms; a plain automation is easier to debug.
