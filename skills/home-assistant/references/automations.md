# Find the missed transition

## Establish what ran

1. Record entity IDs from the registry, integration, raw state strings, relevant attributes, units and timestamps around the event. A translated label or rounded card can conceal a state change. Check whether an automation is enabled and loaded. Capture its trace before reload or restart. Supply a stable, unique YAML `id` for saved traces.
2. No trace? Check retention first, then whether the specified event occurred after listening began. Compare trigger ID, entity, attribute, event payload, source state, target state, time zone and weekday. A numeric trigger fires on entering the specified range. A sensor already below 20 may stay there indefinitely without crossing. A state trigger with `to: null` ignores attribute-only changes. For brightness changes, select the attribute explicitly.
3. Trace present? Read from the first trigger through rendered variables, top-level conditions, each branch, waits and errors. Conditions sample the current state when evaluated. They do not wait. In `choose`, the first matching branch wins. Record the branch that matched and the first unexpected value.
4. **Run actions** skips triggers and top-level conditions. Trigger-specific variables may be absent and conditions inside actions still matter. It can operate real devices. Reproduce the actual transition on isolated helpers and compare the trace. An accepted action can still target the wrong entity, be overwritten by a second automation or fail at the device.
5. Check context, other writers, scenes, timers, schedules and manual changes. A successfully dispatched command followed by a stale report calls for independent readback and bounded retries. Avoid toggle-based retries.

See [traces](https://www.home-assistant.io/docs/automation/troubleshooting/), [triggers](https://www.home-assistant.io/docs/automation/trigger/), [conditions](https://www.home-assistant.io/docs/automation/condition/) and [Developer Tools](https://www.home-assistant.io/docs/tools/dev-tools/).

## Author in the right place

- A single automation in the UI YAML editor is a mapping. A file included as `automation: !include automations.yaml` contains a list of mappings. A package can contain an `automation:` list alongside helper definitions. Keep one owner for each definition. Preserve unrelated keys and existing IDs. Never paste a full package into a single automation editor.
- Follow the installed release's [YAML schema](https://www.home-assistant.io/docs/automation/yaml/) and existing style. Quote state strings like `"on"` and `"off"`. For reusable [blueprints](https://www.home-assistant.io/docs/blueprint/), constrain selectors to the intended domain, expose units and defaults, and bind inputs to variables before using them in templates. Test each consuming instance before upgrading a shared blueprint.
- For a numeric [template](https://www.home-assistant.io/integrations/template/) sensor use an availability check and nullable conversion. Example excerpt inside one sensor definition:

```yaml
availability: "{{ is_number(states('sensor.lab_power_w')) }}"
state: "{{ states('sensor.lab_power_w') | float(none) }}"
unit_of_measurement: W
```

Check units, plausible range, freshness and source availability independently. Zero is a valid observation. Avoid converting missing values to zero. A stable value can be healthy, so use a heartbeat or measurement timestamp when available. Render with valid, zero, unknown, unavailable and malformed inputs in the [template editor](https://www.home-assistant.io/docs/configuration/templating/). Test context-dependent expressions in the real trace.

## Concurrency and recovery

| Requirement | Mode and test |
| --- | --- |
| Ignore repeats while busy | `single`. Prove a dropped second request is acceptable. |
| Latest state wins | `restart`. A qualifying new run cancels the previous sequence. Check what happens if cleanup after a delay is skipped. |
| Serialize independent requests | `queued`. Bound the queue and recheck override and freshness before execution. Stale work may no longer be valid. |
| Independent targets can overlap | `parallel`. Bound concurrency and prevent two runs writing competing states. |

A mode applies to that automation only. Use explicit desired states, separate enable/override from demand, hysteresis for oscillation and minimum run/rest intervals where required. Bound waits and define timeout behavior. Test double events, stale data and manual override during a wait. See [modes](https://www.home-assistant.io/docs/automation/modes/) and [script syntax](https://www.home-assistant.io/docs/scripts/).

A trigger's `for` hold does not survive restart or automation reload. For a deadline that must survive, persist the due date and time plus a pending flag, define a time zone and a maximum lateness. Reconcile on the deadline, startup, data recovery and a bounded periodic check. Re-read current intent, override, safety conditions and actual state before any action. Retire completed or expired work. Do not replay an old unlock or other hazardous command. A [restored timer](https://www.home-assistant.io/integrations/timer/) can expire while Home Assistant is down without a subsequent finish event.

Example. A motion light stays on after a second detection. Compare the second trace with the first delay. If the second run cancelled the first before its off action, ensure an explicit path still evaluates the off deadline even when occupancy changes during restart. Verify a manual hold prevents automatic shutoff.
