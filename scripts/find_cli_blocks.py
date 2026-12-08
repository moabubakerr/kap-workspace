"""Print the latest bash code blocks from a Claude session log that contain a pattern.

Usage: python find_cli_blocks.py <session.jsonl> <pattern> [how many, default 2]
"""
import json
import re
import sys

path, pat = sys.argv[1], sys.argv[2]
n = int(sys.argv[3]) if len(sys.argv) > 3 else 2
found = []
with open(path, encoding="utf-8") as f:
    for line in f:
        try:
            rec = json.loads(line)
        except ValueError:
            continue
        msg = rec.get("message") or {}
        if msg.get("role") != "assistant":
            continue
        content = msg.get("content")
        texts = [content] if isinstance(content, str) else [c.get("text", "") for c in content or [] if isinstance(c, dict) and c.get("type") == "text"]
        for t in texts:
            for block in re.findall(r"```(?:bash|sh)?\n(.*?)```", t, re.S):
                if pat in block:
                    found.append(block)
seen = []
for b in reversed(found):
    if b not in seen:
        seen.append(b)
    if len(seen) >= n:
        break
for b in seen:
    print("-----")
    print(b)
