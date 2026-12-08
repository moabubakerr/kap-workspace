#!/usr/bin/env python3
"""
Logging pass-through gateway for an OpenAI-compatible model server (vLLM).

KAP's model provider points at this gateway instead of vLLM. Every request is
forwarded unchanged (streaming included) and the request + response are
appended to a JSONL log, so we can see exactly what KAP sends the model.

Standard library only (Python 3.8+).

    python3 gateway.py --listen 127.0.0.1:8090 --upstream http://<vllm-host>:<port>

If KAP's provider base_url was  http://<vllm-host>:<port>/v1
set it to                       http://127.0.0.1:8090/v1
(the path is forwarded as-is, so /v1/chat/completions reaches vLLM unchanged).
"""
import argparse
import http.client
import json
import os
import ssl
import sys
import threading
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

HOP_BY_HOP = {"connection", "keep-alive", "proxy-authenticate", "proxy-authorization", "te", "trailers", "transfer-encoding", "upgrade", "content-length", "host"}
REDACT = {"authorization", "api-key", "x-api-key", "cookie"}

LOCK = threading.Lock()


def redact(headers):
    return {k: ("<redacted>" if k.lower() in REDACT else v) for k, v in headers.items()}


def parse_json(raw):
    try:
        return json.loads(raw.decode("utf-8"))
    except Exception:
        return raw.decode("utf-8", errors="replace")


class Gateway(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    upstream = None  # set in main
    log_path = None
    verify_tls = True

    def log_message(self, fmt, *args):  # quieter console output
        sys.stderr.write("%s %s\n" % (time.strftime("%H:%M:%S"), fmt % args))

    def do_GET(self):
        self._proxy()

    def do_POST(self):
        self._proxy()

    def _proxy(self):
        rid = uuid.uuid4().hex[:12]
        started = time.time()
        length = int(self.headers.get("Content-Length") or 0)
        body = self.rfile.read(length) if length else b""

        up = urlsplit(self.upstream)
        if up.scheme == "https":
            ctx = ssl.create_default_context() if self.verify_tls else ssl._create_unverified_context()
            conn = http.client.HTTPSConnection(up.hostname, up.port or 443, timeout=600, context=ctx)
        else:
            conn = http.client.HTTPConnection(up.hostname, up.port or 80, timeout=600)
        path = (up.path.rstrip("/") + self.path) if up.path not in ("", "/") else self.path
        headers = {k: v for k, v in self.headers.items() if k.lower() not in HOP_BY_HOP}
        headers["Host"] = up.netloc

        entry = {
            "id": rid,
            "ts": time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(started)),
            "method": self.command,
            "path": self.path,
            "request_headers": redact(dict(self.headers.items())),
            "request": parse_json(body) if body else None,
        }

        try:
            conn.request(self.command, path, body=body or None, headers=headers)
            resp = conn.getresponse()
        except Exception as exc:  # upstream down / unreachable
            entry.update(status=502, error=repr(exc), duration_ms=int((time.time() - started) * 1000))
            self._write_log(entry)
            msg = json.dumps({"error": "gateway could not reach upstream", "detail": repr(exc)}).encode()
            self.send_response(502)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(msg)))
            self.end_headers()
            self.wfile.write(msg)
            return

        streaming = "text/event-stream" in (resp.getheader("Content-Type") or "")
        self.send_response(resp.status)
        for k, v in resp.getheaders():
            if k.lower() not in HOP_BY_HOP:
                self.send_header(k, v)

        captured = []
        if streaming:
            self.send_header("Transfer-Encoding", "chunked")
            self.end_headers()
            while True:
                chunk = resp.read1(8192)
                if not chunk:
                    break
                captured.append(chunk)
                self.wfile.write(b"%x\r\n%s\r\n" % (len(chunk), chunk))
                self.wfile.flush()
            self.wfile.write(b"0\r\n\r\n")
        else:
            data = resp.read()
            captured.append(data)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        conn.close()

        raw = b"".join(captured)
        entry.update(
            status=resp.status,
            streamed=streaming,
            response=raw.decode("utf-8", errors="replace") if streaming else parse_json(raw),
            duration_ms=int((time.time() - started) * 1000),
        )
        self._write_log(entry)

    def _write_log(self, entry):
        line = json.dumps(entry, ensure_ascii=False)
        with LOCK:
            with open(self.log_path, "a", encoding="utf-8") as f:
                f.write(line + "\n")
        req = entry.get("request") if isinstance(entry.get("request"), dict) else {}
        sys.stderr.write(
            "  -> %s %s model=%s messages=%s stream=%s status=%s %sms\n"
            % (entry["method"], entry["path"], req.get("model"), len(req.get("messages", []) or []), req.get("stream"), entry.get("status"), entry.get("duration_ms"))
        )


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--listen", default="127.0.0.1:8090", help="host:port to listen on")
    ap.add_argument("--upstream", required=True, help="vLLM origin, e.g. http://10.0.0.5:8000 (no /v1)")
    ap.add_argument("--log", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "logs", "gateway.jsonl"))
    ap.add_argument("--insecure", action="store_true", help="do not verify upstream TLS")
    a = ap.parse_args()

    os.makedirs(os.path.dirname(a.log), exist_ok=True)
    Gateway.upstream = a.upstream
    Gateway.log_path = a.log
    Gateway.verify_tls = not a.insecure
    host, port = a.listen.rsplit(":", 1)
    srv = ThreadingHTTPServer((host, int(port)), Gateway)
    print("gateway listening on http://%s  ->  %s   log: %s" % (a.listen, a.upstream, a.log), file=sys.stderr)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
