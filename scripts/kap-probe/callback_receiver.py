#!/usr/bin/env python3
"""
Receives KAP job callbacks (the POST KAP sends to `callback_url` when a job
finishes) and appends each one to a JSONL log.

    python3 callback_receiver.py --listen 127.0.0.1:8091
    python3 callback_receiver.py --listen 127.0.0.1:8091 --fail   # answer 503, to see if KAP retries

Standard library only (Python 3.8+).
"""
import argparse
import json
import os
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

REDACT = {"authorization", "cookie", "x-api-key"}


class Receiver(BaseHTTPRequestHandler):
    log_path = None
    fail = False

    def log_message(self, fmt, *args):
        sys.stderr.write("%s %s\n" % (time.strftime("%H:%M:%S"), fmt % args))

    def do_POST(self):
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length) if length else b""
        try:
            body = json.loads(raw.decode("utf-8"))
        except Exception:
            body = raw.decode("utf-8", errors="replace")
        entry = {
            "received_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
            "received_epoch": time.time(),
            "path": self.path,
            "headers": {k: ("<redacted>" if k.lower() in REDACT else v) for k, v in self.headers.items()},
            "body": body,
            "answered": 503 if self.fail else 200,
        }
        with open(self.log_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")
        job = body.get("id") if isinstance(body, dict) else None
        status = body.get("status") if isinstance(body, dict) else None
        sys.stderr.write("  callback: job=%s status=%s -> answering %s\n" % (job, status, entry["answered"]))
        self.send_response(entry["answered"])
        self.send_header("Content-Length", "0")
        self.end_headers()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--listen", default="127.0.0.1:8091")
    ap.add_argument("--fail", action="store_true", help="answer 503 to every callback")
    ap.add_argument("--log", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "logs", "callbacks.jsonl"))
    a = ap.parse_args()
    os.makedirs(os.path.dirname(a.log), exist_ok=True)
    Receiver.log_path = a.log
    Receiver.fail = a.fail
    host, port = a.listen.rsplit(":", 1)
    print("callback receiver on http://%s  (fail=%s)  log: %s" % (a.listen, a.fail, a.log), file=sys.stderr)
    try:
        ThreadingHTTPServer((host, int(port)), Receiver).serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
