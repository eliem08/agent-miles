"""GET /offers.json: the programme's offer feed, public, so shopping agents can find and read it without a key.

It is the same feed `offers` prints (earn rates, live promotions, rewards and what a point is worth), served with
open CORS so an agent running in a browser can read it too. Add a link to it from the merchant's site, for example
<link rel="alternate" type="application/json" title="loyalty offers" href="https://<your app>/offers.json">.
Nothing about members is in it.
"""

from __future__ import annotations

import json
from datetime import date

from .ops import load

STORE_FILE = "agent-miles-miles.json"  # the same programme the API's commands use


def offers(handler):
    prog = load(str(handler.data_dir / STORE_FILE))
    if prog is None:
        return 404, "application/json", b'{"error": "no programme yet"}'
    body = json.dumps(prog.feed(date.today()), indent=2).encode()
    handler.send_response(200)
    handler.send_header("Content-Type", "application/json")
    handler.send_header("Content-Length", str(len(body)))
    handler.send_header("Access-Control-Allow-Origin", "*")
    handler.send_header("Cache-Control", "public, max-age=300")
    handler.send_header("X-Content-Type-Options", "nosniff")
    handler.end_headers()
    handler.wfile.write(body)
    return None  # answered here, with the CORS header


GET_ROUTES = {"/offers.json": offers}
