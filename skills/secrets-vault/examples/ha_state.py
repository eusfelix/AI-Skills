"""Read Home Assistant states. Needs HOMEASSISTANT_URL and HOMEASSISTANT_TOKEN in the environment. Never writes."""

import json
import os
import re
import sys
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener


class NoRedirect(HTTPRedirectHandler):
    """urllib would repeat the Authorization header at the redirect target."""

    def redirect_request(self, *args, **kwargs):
        return None


def main(entities):
    if not entities or not all(re.fullmatch(r"[a-z0-9_]+\.[a-z0-9_]+", e) for e in entities):
        print("usage: ha_state.py sensor.example [more.entities]", file=sys.stderr)
        return 2
    base, token = os.environ.get("HOMEASSISTANT_URL", ""), os.environ.get("HOMEASSISTANT_TOKEN", "")
    if not re.fullmatch(r"https?://[^\s@?#]+", base) or not token:
        print("HOMEASSISTANT_URL or HOMEASSISTANT_TOKEN is missing or invalid", file=sys.stderr)
        return 2
    opener, failed = build_opener(NoRedirect), 0
    for entity in entities:
        request = Request(f"{base.rstrip('/')}/api/states/{entity}",
                          headers={"Authorization": f"Bearer {token}"})
        try:
            with opener.open(request, timeout=15) as response:
                state = json.load(response)
            unit = state.get("attributes", {}).get("unit_of_measurement", "")
            print(f"{entity}\t{state['state']} {unit}".rstrip() + f"\t{state['last_updated']}")
        except HTTPError as error:
            failed = 1
            hint = {401: "token rejected", 404: "unknown entity"}.get(error.code, "request failed")
            print(f"{entity}\tHTTP {error.code} {hint}", file=sys.stderr)
        except (URLError, OSError, ValueError, KeyError) as error:
            failed = 1
            print(f"{entity}\tno valid reply ({type(error).__name__})", file=sys.stderr)
    return failed


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
