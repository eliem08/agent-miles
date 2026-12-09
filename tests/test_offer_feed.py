"""Public offer feed: shopping agents read /offers.json with no API key; no member data in it."""

import contextlib
import io
import json
import pathlib
import tempfile
import threading
import unittest
import urllib.error
import urllib.request

from agent_miles.__main__ import main


class OfferFeedTests(unittest.TestCase):
    def test_feed_is_public_and_has_no_members(self):
        from agent_miles.web import make_server

        with tempfile.TemporaryDirectory() as tmp:
            data = pathlib.Path(tmp)
            store = str(data / "agent-miles-miles.json")
            srv = make_server("127.0.0.1", 0, data, "sk_x")
            threading.Thread(target=srv.serve_forever, daemon=True).start()
            url = f"http://127.0.0.1:{srv.server_address[1]}/offers.json"
            try:
                with self.assertRaises(urllib.error.HTTPError) as cm:
                    urllib.request.urlopen(url, timeout=10)
                cm.exception.close()
                self.assertEqual(cm.exception.code, 404)
                for argv in (
                    ["program-init", "Acme Outdoors", "--rate", "shoes=3"],
                    ["reward-add", "Water bottle", "1500"],
                    ["join", "ana"],
                    ["purchase", "ana", "120"],
                ):
                    with contextlib.redirect_stdout(io.StringIO()):
                        main([*argv, "--store", store])
                with urllib.request.urlopen(url, timeout=10) as r:
                    self.assertEqual(r.headers["Access-Control-Allow-Origin"], "*")
                    feed = json.loads(r.read())
                self.assertEqual(feed["merchant"], "Acme Outdoors")
                self.assertEqual(feed["earn"]["rates_per_usd"]["shoes"], 3.0)
                self.assertEqual(feed["rewards"][0]["value_usd"], 15.0)
                self.assertNotIn("ana", json.dumps(feed))
            finally:
                srv.shutdown()
                srv.server_close()


if __name__ == "__main__":
    unittest.main()
