# Isolate unavailable devices

Start with time of last known good telemetry, scope and recent changes. One missing endpoint suggests power, battery, sleep interval, range or local configuration. All endpoints behind one bridge suggest a shared path. Compare a working neighbor on that same bridge. Preserve diagnostics with identifiers, tokens, security material and location removed. See [integration diagnostics](https://www.home-assistant.io/integrations/diagnostics/).

## MQTT and ESPHome

- Map publisher -> broker -> exact topic and payload -> subscription -> discovery or YAML definition -> entity. Compare timestamps of telemetry and availability. Confirm listener, TLS trust/time, unique client IDs and read/write ACLs for that client. Avoid broad subscriptions that collect household data.
- Separate discovery, availability, state and command topics. Check case, payload types, templates, stable unique IDs and device identifiers. A retained discovery message can recreate a ghost entity. Retained telemetry may describe yesterday. Check the producer, birth, last will, reconnect and republish behavior before clearing anything. Never replay a retained command to test a device.
- Example. A switch moves from the physical button but the dashboard snaps back. Compare the reported state and the mapped payload after a previous command. If the command reached the bridge and telemetry changed, focus on topic mapping or conversion. If telemetry stayed silent, investigate device feedback before enabling optimistic state.
- ESPHome native API and MQTT are distinct paths. Check firmware version, network stability, API connectivity, encryption pairing, logs, power supply and boot loops. Preserve the last working build, secrets and a local recovery route before firmware changes. Verify safe pin behavior through boot and loss of connectivity. Avoid blind OTA retries.

Consult [Home Assistant MQTT](https://www.home-assistant.io/integrations/mqtt/), [Zigbee2MQTT MQTT settings](https://www.zigbee2mqtt.io/guide/configuration/mqtt.html), [ESPHome integration](https://www.home-assistant.io/integrations/esphome/) and [ESPHome recovery](https://esphome.io/components/safe_mode/).

## Radios and controllers

| System | Evidence and next decision |
| --- | --- |
| Zigbee | Identify ZHA or Zigbee2MQTT. One coordinator has one active owner. Verify stable device mapping through VM/container, serial permissions, radio firmware and coordinator logs. Compare mains-powered routers, sleepy devices, obstruction, USB noise and overlapping 2.4 GHz channels. A single link-quality reading cannot justify rebuilding a mesh. |
| Z-Wave | Separate Home Assistant integration, Z-Wave JS server, adapter and node. Check server connection, correct region, controller identity, node interview, security class and sleep behavior. A battery node may need a scheduled wake before configuration completes. Preserve network keys and controller backup privately. |
| Matter | Identify whether Wi-Fi, Ethernet or Thread carries traffic. Check Matter Server, existing fabric membership and IP reachability. Commissioning over Bluetooth can succeed while operational IPv6 discovery fails. Protect setup codes and fabric data. |
| Thread | Confirm the intended Thread network, border router, credentials on the commissioning device, IPv6 routing and multicast discovery across relevant interfaces. A second border router can belong to a different network. Avoid indiscriminate VLAN bridging or disabling firewalls. |

Before changing channels, excluding, resetting, moving coordinators or re-pairing, inventory affected endpoints and automation references, preserve restorable radio data and plan how to avoid simultaneous controllers. A replacement entity can have a different identity even if the display name matches. Validate reporting and availability for both mains and sleeping devices over their expected reporting periods.

Consult [ZHA](https://www.home-assistant.io/integrations/zha/), [Z-Wave JS](https://www.home-assistant.io/integrations/zwave_js/), [Matter](https://www.home-assistant.io/integrations/matter/) and [Thread](https://www.home-assistant.io/integrations/thread/).
