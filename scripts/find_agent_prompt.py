"""Print the text around an agent's name in a Claude Code transcript (JSONL), to recover a prompt.

    python scripts/find_agent_prompt.py <transcript.jsonl> <agent name> [chars after] [out file]
"""
import json
import sys


def texts(obj):
    if isinstance(obj, str):
        yield obj
    elif isinstance(obj, dict):
        for v in obj.values():
            yield from texts(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from texts(v)


def main():
    path, name = sys.argv[1], sys.argv[2]
    after = int(sys.argv[3]) if len(sys.argv) > 3 else 6000
    out = open(sys.argv[4], "w", encoding="utf-8") if len(sys.argv) > 4 else sys.stdout
    marker = sys.argv[5] if len(sys.argv) > 5 else f"{name}`\n- **Type:**"
    with open(path, encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            if name not in line:
                continue
            try:
                rec = json.loads(line)
            except ValueError:
                continue
            for t in texts(rec):
                i = t.find(marker)
                if i >= 0:
                    out.write(f"===== line {n}\n{t[i:i + after]}\n\n")


if __name__ == "__main__":
    main()
