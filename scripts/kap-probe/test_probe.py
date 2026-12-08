"""
Tests for the probe kit: the gateway forwards normal and streamed responses
unchanged and logs them; inspect_trace rebuilds tool calls; the callback
receiver logs and answers. Fake upstream, all in-process.

    pytest -q test_probe.py
"""
import http.client
import json
import os
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import callback_receiver  # noqa: E402
import gateway  # noqa: E402

TOOL_REPLY = {
    "choices": [{"message": {"role": "assistant", "content": None, "tool_calls": [{"id": "c1", "type": "function", "function": {"name": "find_indicator", "arguments": "{\"text\": \"x\"}"}}]}}],
    "usage": {"prompt_tokens": 50, "completion_tokens": 7, "total_tokens": 57},
}
SSE = [
    {"choices": [{"delta": {"content": "Exports were "}}]},
    {"choices": [{"delta": {"content": "32.04%."}}]},
    {"choices": [], "usage": {"prompt_tokens": 80, "completion_tokens": 5, "total_tokens": 85}},
]


class FakeVLLM(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    seen_auth = []

    def log_message(self, *a):
        pass

    def do_GET(self):
        body = json.dumps({"data": [{"id": "qwen"}]}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        FakeVLLM.seen_auth.append(self.headers.get("Authorization"))
        req = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if req.get("stream"):
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Transfer-Encoding", "chunked")
            self.end_headers()
            for ev in SSE + ["[DONE]"]:
                data = ("data: %s\n\n" % (ev if isinstance(ev, str) else json.dumps(ev))).encode()
                self.wfile.write(b"%x\r\n%s\r\n" % (len(data), data))
            self.wfile.write(b"0\r\n\r\n")
        else:
            body = json.dumps(TOOL_REPLY).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)


def serve(handler):
    srv = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


def start_gateway(tmp_path):
    up = serve(FakeVLLM)
    gateway.Gateway.upstream = "http://127.0.0.1:%d" % up.server_address[1]
    gateway.Gateway.log_path = str(tmp_path / "gateway.jsonl")
    gw = serve(gateway.Gateway)
    return up, gw


def log_lines(path, n=1, timeout=3.0):
    """The gateway logs after the response is sent, so wait for the line(s)."""
    import time

    end = time.time() + timeout
    while time.time() < end:
        if path.exists():
            lines = path.read_text(encoding="utf-8").splitlines()
            if len(lines) >= n:
                return [json.loads(x) for x in lines]
        time.sleep(0.02)
    raise AssertionError("gateway log has fewer than %d line(s)" % n)


def post(port, path, payload):
    c = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
    c.request("POST", path, body=json.dumps(payload), headers={"Content-Type": "application/json", "Authorization": "Bearer secret-key"})
    r = c.getresponse()
    return r.status, r.getheader("Content-Type"), r.read()


def test_forwards_non_streaming_and_logs(tmp_path):
    up, gw = start_gateway(tmp_path)
    try:
        status, _, body = post(gw.server_address[1], "/v1/chat/completions", {"model": "qwen", "messages": [{"role": "user", "content": "hello probe-1"}]})
        assert status == 200
        assert json.loads(body) == TOOL_REPLY
        entry = log_lines(tmp_path / "gateway.jsonl")[0]
        assert entry["path"] == "/v1/chat/completions"
        assert entry["response"] == TOOL_REPLY
        assert entry["request_headers"]["Authorization"] == "<redacted>"
        assert FakeVLLM.seen_auth[-1] == "Bearer secret-key"  # forwarded to upstream unchanged
    finally:
        gw.shutdown()
        up.shutdown()


def test_forwards_stream_unchanged(tmp_path):
    up, gw = start_gateway(tmp_path)
    try:
        status, ctype, body = post(gw.server_address[1], "/v1/chat/completions", {"model": "qwen", "stream": True, "messages": [{"role": "user", "content": "x"}]})
        assert status == 200 and "text/event-stream" in ctype
        text = body.decode()
        assert "Exports were " in text and "[DONE]" in text
        entry = log_lines(tmp_path / "gateway.jsonl")[0]
        assert entry["streamed"] is True and "32.04%" in entry["response"]
    finally:
        gw.shutdown()
        up.shutdown()


def test_get_models_passes_through(tmp_path):
    up, gw = start_gateway(tmp_path)
    try:
        c = http.client.HTTPConnection("127.0.0.1", gw.server_address[1], timeout=10)
        c.request("GET", "/v1/models")
        r = c.getresponse()
        assert r.status == 200 and json.loads(r.read())["data"][0]["id"] == "qwen"
    finally:
        gw.shutdown()
        up.shutdown()


def test_upstream_down_returns_502_and_logs(tmp_path):
    gateway.Gateway.upstream = "http://127.0.0.1:9"  # nothing listens on the discard port
    gateway.Gateway.log_path = str(tmp_path / "gateway.jsonl")
    gw = serve(gateway.Gateway)
    try:
        status, _, _ = post(gw.server_address[1], "/v1/chat/completions", {"model": "qwen", "messages": []})
        assert status == 502
        assert log_lines(tmp_path / "gateway.jsonl")[0]["status"] == 502
    finally:
        gw.shutdown()


def test_inspect_trace_rebuilds_calls(tmp_path):
    up, gw = start_gateway(tmp_path)
    try:
        port = gw.server_address[1]
        post(port, "/v1/chat/completions", {"model": "qwen", "tools": [{"type": "function", "function": {"name": "find_indicator"}}], "messages": [{"role": "user", "content": "exports probe-42"}]})
        post(port, "/v1/chat/completions", {"model": "qwen", "stream": True, "messages": [{"role": "user", "content": "exports probe-42"}, {"role": "tool", "tool_call_id": "c1", "content": "{\"indicator_id\": 7}"}]})
        log_lines(tmp_path / "gateway.jsonl", n=2)
        out = subprocess.run([sys.executable, os.path.join(HERE, "inspect_trace.py"), "--log", str(tmp_path / "gateway.jsonl"), "--contains", "probe-42"], capture_output=True, text=True, check=True).stdout
        assert "2 model calls" in out
        assert "tool call: find_indicator" in out
        assert "[tool result c1]" in out
        assert "Exports were 32.04%." in out
        assert "requests ask for streaming:  [False, True]" in out
    finally:
        gw.shutdown()
        up.shutdown()


def test_callback_receiver_logs_and_can_fail(tmp_path):
    callback_receiver.Receiver.log_path = str(tmp_path / "callbacks.jsonl")
    for fail, expected in ((False, 200), (True, 503)):
        callback_receiver.Receiver.fail = fail
        srv = serve(callback_receiver.Receiver)
        try:
            status, _, _ = post(srv.server_address[1], "/callbacks/kap", {"id": "job-1", "status": "succeeded"})
            assert status == expected
        finally:
            srv.shutdown()
    lines = [json.loads(x) for x in (tmp_path / "callbacks.jsonl").read_text(encoding="utf-8").splitlines()]
    assert [x["answered"] for x in lines] == [200, 503]
    assert lines[0]["body"]["status"] == "succeeded"
    assert lines[0]["headers"]["Authorization"] == "<redacted>"
