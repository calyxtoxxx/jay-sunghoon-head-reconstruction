"""No-cache local server for the versioned Sunghoon showcase."""
import argparse
import functools
import http.server
from pathlib import Path


class NoCacheHandler(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Cache-Control", "no-store, no-cache, must-revalidate, max-age=0")
        self.send_header("Pragma", "no-cache")
        self.send_header("Expires", "0")
        super().end_headers()

    def log_message(self, fmt, *args):
        # keep the background log quiet
        return


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8766)
    ap.add_argument("--bind", default="127.0.0.1")
    ap.add_argument("--dir", default=str(Path(__file__).resolve().parent.parent / "showcase"))
    args = ap.parse_args()
    handler = functools.partial(NoCacheHandler, directory=args.dir)
    http.server.ThreadingHTTPServer.allow_reuse_address = True
    with http.server.ThreadingHTTPServer((args.bind, args.port), handler) as srv:
        print(f"Sunghoon showcase: http://{args.bind}:{args.port}/", flush=True)
        srv.serve_forever()


if __name__ == "__main__":
    main()
