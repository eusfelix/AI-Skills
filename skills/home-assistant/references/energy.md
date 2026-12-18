# Energy, dashboards and history

## Reconcile a measurement

1. Draw the meter boundary. Mark grid import/export, solar production, battery charge/discharge and downstream loads. Record sign, raw unit, scale, sampling interval and reset behavior for each. Avoid summing a parent meter with its children.
2. Compare raw sensor -> state and attributes -> statistics -> dashboard for the same interval. Check entity identity after replacements, device class, unit, state class, recorder exclusions, statistics issues, last update and local day boundaries. A tariff change or daylight-saving transition can split a period.
3. Power in W or kW is instantaneous. Energy in Wh or kWh accumulates over time. Prefer a reliable cumulative energy meter. For power only, select an [integration method](https://www.home-assistant.io/integrations/integration/) that matches the signal. A left sum fits piecewise constant loads reporting at transitions. A trapezoid can overestimate a long idle period before a jump. Flag gaps rather than treating stale power as continuous.
4. For a monotonically increasing counter that periodically resets consider `total_increasing`. Investigate spurious drops before accepting reset detection. A signed net balance may decrease normally and needs suitable `total` semantics. Verify meter type, offsets, tariff, cycle and delta versus absolute input before configuring a [utility meter](https://www.home-assistant.io/integrations/utility_meter/).
5. Example. A steady 600 W for 30 minutes contributes 0.30 kWh. If a chart adds 300 kWh, check the Wh/kWh conversion at every step. If a day doubles, compare the pre-reset value, restored state, second meter and duplicated input before correcting history.

For a simple site without batteries, compare consumption with import + solar generation - export. With storage include discharge and subtract charge at a consistent measurement boundary, allowing for conversion loss. Compare against a physical meter over several aligned intervals. See [energy management](https://www.home-assistant.io/docs/energy/).

## Dashboard and recorder

If one user sees a blank card while the entity is healthy, check user visibility, card conditions, entity rename, dashboard owner, resource loading and custom card compatibility. Reproduce with a built-in card on an isolated view. Hidden controls do not establish authorization. Make units, stale data and unavailable states visible. Keep consequential controls separate from read-only status.

For slow history or database growth, check free space, write errors, storage latency, database backend, purge status and high-frequency state or attribute churn. Compare raw history and long-term statistics retention. Estimate the effect of excluding one noisy source on graphs, automations and energy data. Preserve a consistent backup and disk headroom before maintenance. Avoid deleting the database, modifying tables directly or purging evidence as a first step. Verify fresh samples, a completed statistics interval and historical continuity.

Consult [dashboards](https://www.home-assistant.io/dashboards/) and [recorder](https://www.home-assistant.io/integrations/recorder/).
