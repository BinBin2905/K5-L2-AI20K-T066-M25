"""Generate public settings and optionally serve just the landing directory."""
import argparse
import json
import sys
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from backend_api.m25_env import origin


class LandingHandler(SimpleHTTPRequestHandler):
    def send_head(self):
        if Path(self.translate_path(self.path)).suffix.lower() in {".py", ".pyc"}:
            self.send_error(404)
            return None
        return super().send_head()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--build", action="store_true", help="Only generate the static site configuration")
    args = parser.parse_args()
    site = Path(__file__).resolve().parent
    address = origin("LANDING_URL")
    frontend = origin("FRONTEND_URL").geturl()
    (site / "config.js").write_text(
        f"window.M25_FRONTEND = {json.dumps(frontend)};\n", encoding="utf8"
    )
    if not args.build:
        handler = partial(LandingHandler, directory=str(site))
        with ThreadingHTTPServer((address.hostname, address.port), handler) as server:
            print(address.geturl(), flush=True)
            server.serve_forever()
