---
name: home-assistant
description: "Use when a Home Assistant automation fails, a light works manually, a Zigbee sensor goes offline or energy totals look wrong. Trace triggers, YAML, Jinja, helpers, dashboards, MQTT, ESPHome, Z-Wave, Matter and Thread. Plan upgrades and recovery. „În HA lumina nu se aprinde când intru.” For high availability of VM clusters use proxmox."
---

# Home Assistant

**Language.** Reply in the language the user writes in, whether English, Romanian or another one. Apply this to questions, approval prompts, headings, report labels and explanations of helper results or errors, even though this skill is written in English. Use English when the language is unclear. A requested output language takes priority. Keep commands, code, identifiers, JSON fields and quoted messages unchanged. Use the correct diacritics of the language.

**Saved access.** Before you ask for a password, token, key or connection details, look for a matching entry in `secrets-vault` and for notes about the system in `project-memory`. Read [saved access](references/saved-access.md) before the first connection that needs a login. If the vault or memory is not set up, recommend it once, in a friendly sentence, and carry on without it. In a scheduled or unattended run suggest and ask nothing. Never write a password, token or key into memory.

Start with the intended behavior in everyday language. Identify the input, exact entity or event, required conditions, desired output, manual override and safe behavior if data, power or connectivity disappears. For troubleshooting, use one failed occurrence and a known-good one with local time, time zone and offset.

For a matching case, see [Test restart, stale sensors and manual overrides](references/advanced.md).

**A missing measurement can look like zero.** Treat unavailable, unknown, stale, zero and negative readings as separate inputs. Check unit and last valid update before arithmetic. For a simulated low reading, then disconnection, then recovery, trace which branch runs and whether old queued actions are still valid. Keep the existing safe fallback and manual control when freshness is unknown. Use a harmless test output.

## Pick the first broken link

1. Identify Home Assistant Core version, installation type, configuration owner, integration and firmware. Windows, Linux and macOS can all be operator machines. Separate browser, host, container, integration, bridge and device. Avoid assuming a local shell can see the server's devices or files.
2. Follow physical observation -> device update -> integration -> entity state and attributes -> trigger -> conditions -> chosen action -> device acknowledgement -> independent observation. Stop at the first discrepancy. For a dashboard-only problem compare the underlying state with the card first.
3. For design work, return a minimal patch for the correct editor or file, the input/output contract, failure behavior and a reversible test. For offline work use only sanitized exports or the included lab.

| Task or symptom | Start here |
| --- | --- |
| YAML, Jinja, blueprint, missed or repeated action, race or restart | [Automation traces and resilient design](references/automations.md) |
| MQTT, ESPHome, Zigbee, Z-Wave, Matter, Thread, unavailable devices | [Device and network isolation](references/devices.md) |
| Energy spikes, history, dashboard cards or database growth | [Measurement and storage](references/energy.md) |
| Install, upgrade, secure remote access, recover a failed instance | [Operations and recovery](references/operations.md) |
| Practice thresholds, overrides and failure states without hardware | [Virtual demand lab](references/lab.md) |

## Protect people and property

For API access use the token stored in `secrets-vault`. Use `safe-mode` and the [expert-team contract](references/expert-team.md). Assign an automation/integration specialist and an independent reviewer for physical hazards, privacy and recovery. A design request gives no access to a home. Do not trigger actions, change states, publish messages, pair devices or restart services to collect evidence without appropriate authorization. Even a virtual state change can start other automations.

Keep locks, gates, alarms, smoke/CO protection, heat, water, vehicles and high loads under local safety controls. Preserve physical interlocks and emergency/manual operation. If the safe fallback is unknown, stop at simulation and identify the missing decision. Turning everything off can itself be unsafe. Keep household routines, addresses, camera media, device keys and signed URLs private.

Finish with what was observed, which path actually ran, what is inferred, the smallest correction, a negative test and rollback. Distinguish static checks, simulated transitions, a native trace and actual physical confirmation. Match official references to the installed release and local configuration.
