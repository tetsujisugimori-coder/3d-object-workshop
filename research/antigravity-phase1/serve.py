"""Local and home-LAN static HTTP server for Antigravity Phase 1 exhibition."""
import argparse
import webbrowser
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from ipaddress import ip_address, ip_network
from pathlib import Path
from threading import Thread
from urllib.parse import unquote, urlsplit

# Serve from repository root so ../../../vendor/ resolves cleanly, or standalone ZIP root
BASE_DIR = Path(__file__).resolve().parent
REPO_ROOT = BASE_DIR.parent.parent
SERVE_ROOT = (REPO_ROOT if (REPO_ROOT / "vendor" / "build" / "three.module.js").exists() else BASE_DIR).resolve()
DEFAULT_PATH = "/research/antigravity-phase1/viewer/" if SERVE_ROOT == REPO_ROOT.resolve() else "/viewer/"


class SafeHandler(SimpleHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    extensions_map = {
        **SimpleHTTPRequestHandler.extensions_map,
        ".js": "text/javascript; charset=utf-8",
        ".mjs": "text/javascript; charset=utf-8",
        ".css": "text/css; charset=utf-8",
        ".json": "application/json; charset=utf-8",
        ".glb": "model/gltf-binary",
        ".png": "image/png",
    }

    def list_directory(self, path):
        self.send_error(404)
        return None

    def send_head(self):
        decoded = unquote(urlsplit(self.path).path)
        parts = decoded.strip("/").split("/")
        local = Path(self.translate_path(self.path)).resolve()
        if not local.is_relative_to(SERVE_ROOT) or any(x in (".", "..") or "\\" in x for x in parts):
            self.send_error(404)
            return None
        return super().send_head()


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--lan", help="Private IPv4 address for iPhone/LAN test")
    p.add_argument("--lan-stdin", action="store_true")
    p.add_argument("--port", type=int, default=8791)
    p.add_argument("--no-open", action="store_true")
    args = p.parse_args()

    addr = "127.0.0.1"
    if args.lan_stdin:
        args.lan = input("Enter private IPv4 address (e.g. 192.168.x.x): ").strip()
    if args.lan:
        ip = ip_address(args.lan)
        if ip.version != 4 or not any(ip in ip_network(n) for n in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")):
            p.error("Private IPv4 address required for LAN mode.")
        addr = str(ip)

    with ThreadingHTTPServer((addr, args.port), partial(SafeHandler, directory=str(SERVE_ROOT))) as srv:
        url = f"http://{addr}:{srv.server_port}{DEFAULT_PATH}"
        print(f"Antigravity Phase 1 Exhibition: {url}\nPress Ctrl+C to stop.", flush=True)
        if not args.no_open and not args.lan:
            Thread(target=lambda: webbrowser.open(url), daemon=True).start()
        try:
            srv.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
