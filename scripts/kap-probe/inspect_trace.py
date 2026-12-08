#!/usr/bin/env python3
"""
Reads the gateway log and prints each model call as a readable trace:
messages sent (roles, tool results), the model's reply (text, tool calls),
token usage and duration. Also answers the Check 2 questions.

    python3 inspect_trace.py                       # every call in the log
    python3 inspect_trace.py --contains "non-hydrocarbon"   # only calls whose messages contain this text
    python3 inspect_trace.py --full                # do not truncate long texts

Standard library only (Python 3.8+).
"""
import argparse
import json
import os


def short(text, n):
    text = "" if text is None else str(text)
    text = text.replace("\n", " ")
    return text if len(text) <= n else text[: n - 1] + "…"


def content_text(content):
    if isinstance(content, list):  # OpenAI content parts
        return " ".join(p.get("text", "") for p in content if isinstance(p, dict))
    return content or ""


def parse_stream(raw):
    """Rebuild text, tool calls and usage from an SSE stream."""
    text, tools, usage = [], {}, None
    for line in raw.splitlines():
        line = line.strip()
        if not line.startswith("data:"):
            continue
        data = line[5:].strip()
        if data == "[DONE]":
            break
        try:
            ev = json.loads(data)
        except Exception:
            continue
        usage = ev.get("usage") or usage
        for ch in ev.get("choices", []):
            d = ch.get("delta", {})
            if d.get("content"):
                text.append(d["content"])
            for tc in d.get("tool_calls", []) or []:
                t = tools.setdefault(tc.get("index", 0), {"name": "", "arguments": ""})
                fn = tc.get("function", {})
                t["name"] += fn.get("name") or ""
                t["arguments"] += fn.get("arguments") or ""
    return "".join(text), list(tools.values()), usage


def reply_of(entry):
    resp = entry.get("response")
    if entry.get("streamed"):
        return parse_stream(resp or "")
    if not isinstance(resp, dict):
        return (str(resp) if resp else ""), [], None
    msg = (resp.get("choices") or [{}])[0].get("message", {}) or {}
    tools = [{"name": (t.get("function") or {}).get("name"), "arguments": (t.get("function") or {}).get("arguments")} for t in msg.get("tool_calls") or []]
    return content_text(msg.get("content")), tools, resp.get("usage")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--log", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "logs", "gateway.jsonl"))
    ap.add_argument("--contains", help="only calls whose messages contain this text")
    ap.add_argument("--full", action="store_true")
    a = ap.parse_args()
    n = 100000 if a.full else 220

    entries = []
    with open(a.log, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                entries.append(json.loads(line))

    calls = [e for e in entries if isinstance(e.get("request"), dict) and "messages" in e["request"]]
    if a.contains:
        needle = a.contains.lower()
        calls = [e for e in calls if needle in json.dumps(e["request"].get("messages"), ensure_ascii=False).lower()]

    print("%d model calls (of %d logged requests)\n" % (len(calls), len(entries)))
    findings = {"stream": set(), "tools_declared": set(), "tool_calls": 0, "tool_msgs": 0, "headers": set()}

    for i, e in enumerate(calls, 1):
        req = e["request"]
        msgs = req.get("messages", [])
        findings["stream"].add(bool(req.get("stream")))
        for t in req.get("tools") or []:
            findings["tools_declared"].add((t.get("function") or {}).get("name"))
        findings["headers"].update(k for k in e.get("request_headers", {}) if k.lower() not in ("content-length", "content-type", "host", "accept", "accept-encoding", "connection", "user-agent"))
        print("=" * 100)
        print("#%d  %s  %s  model=%s  stream=%s  status=%s  %s ms" % (i, e["ts"], e["path"], req.get("model"), req.get("stream"), e.get("status"), e.get("duration_ms")))
        print("    tools offered: %s" % ", ".join((t.get("function") or {}).get("name", "?") for t in req.get("tools") or []) or "    tools offered: none")
        for m in msgs:
            role = m.get("role")
            if role == "tool":
                findings["tool_msgs"] += 1
                print("    [tool result %s] %s" % (m.get("tool_call_id", ""), short(content_text(m.get("content")), n)))
            elif m.get("tool_calls"):
                for t in m["tool_calls"]:
                    fn = t.get("function") or {}
                    print("    [%s → tool call] %s(%s)" % (role, fn.get("name"), short(fn.get("arguments"), n)))
            else:
                print("    [%s] %s" % (role, short(content_text(m.get("content")), n)))
        text, tools, usage = reply_of(e)
        findings["tool_calls"] += len(tools)
        print("  reply:")
        if text:
            print("    text: %s" % short(text, n))
        for t in tools:
            print("    tool call: %s(%s)" % (t["name"], short(t["arguments"], n)))
        if usage:
            print("    tokens: prompt=%s completion=%s total=%s" % (usage.get("prompt_tokens"), usage.get("completion_tokens"), usage.get("total_tokens")))
        print()

    print("=" * 100)
    print("CHECK 2 — what KAP sends the model")
    print("  requests ask for streaming:  %s" % sorted(findings["stream"]))
    print("  tools declared to the model: %s" % (sorted(x for x in findings["tools_declared"] if x) or "none"))
    print("  tool calls in replies:       %d    tool-result messages: %d" % (findings["tool_calls"], findings["tool_msgs"]))
    print("  extra request headers:       %s   (look for a job / request id here)" % (sorted(findings["headers"]) or "none"))
    print("  user_prompt verbatim?        run again with --contains \"<a distinctive phrase from your prompt>\"")


if __name__ == "__main__":
    main()
