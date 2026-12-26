"""Serve the production build on loopback at the GitHub Pages project path."""

import argparse
import mimetypes
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit

PREFIX = "/autotwin-l5/"
DIST = Path(__file__).resolve().parents[1] / "web/dist"


class Preview(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        self.send_asset(body=True)

    def do_HEAD(self) -> None:
        self.send_asset(body=False)

    def send_asset(self, *, body: bool) -> None:
        path = unquote(urlsplit(self.path).path)
        if not path.startswith(PREFIX):
            self.send_error(404)
            return
        relative = path.removeprefix(PREFIX) or "index.html"
        if any(char in relative for char in ("\\", ":", "\x00")) or ".." in relative.split("/"):
            self.send_error(404)
            return
        asset = (DIST / relative).resolve()
        if not asset.is_relative_to(DIST.resolve()) or not asset.is_file():
            self.send_error(404)
            return
        mime = mimetypes.guess_type(asset.name)[0] or "application/octet-stream"
        if asset.suffix == ".js":
            mime = "text/javascript"
        self.send_response(200)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(asset.stat().st_size))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        if body:
            self.wfile.write(asset.read_bytes())


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=4173, help="Use 0 to select an unused port")
    args = parser.parse_args()
    if not (DIST / "index.html").is_file():
        parser.error("Build web/dist first with uv run python scripts/check.py")
    with ThreadingHTTPServer(("127.0.0.1", args.port), Preview) as server:
        print(f"Preview at http://127.0.0.1:{server.server_port}{PREFIX}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
