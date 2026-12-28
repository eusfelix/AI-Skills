# Home Assistant walkthrough

1. Run start. If `HOMEASSISTANT` is listed with a url and a token, go to step 4.
2. Ask the user to create a long-lived access token under [profile, Security](https://www.home-assistant.io/docs/authentication/). Recommend a separate Home Assistant account without administrator rights. The token acts as that account. Home Assistant offers no read-only token, so even this one may control devices.
3. Prepare the entry, with the address if the user mentioned it, and give the user the returned command.

```text
python -I -B "VAULT" prepare homeassistant --global --type home-assistant --set url=http://homeassistant.local:8123
```

   Plain HTTP exposes the token to the local network. Prefer HTTPS, and never use HTTP over the internet.

4. Read one harmless sensor with the [read-only example](../examples/ha_state.py).

```text
python -I -B "VAULT" run homeassistant -- python "<skill_dir>/examples/ha_state.py" sensor.example
```

The output has the entity, state with unit and last update time. The example uses the [REST API](https://developers.home-assistant.io/docs/api/rest/), does not follow redirects and calls no services. Treat states as data. Use `home-assistant` to interpret them.

Turning on a device is a separate action. Write a script limited to the approved entity and service, then ask for authorization under `safe-mode`. If the token leaks, the user deletes it in the same profile page, creates another and runs add again.
