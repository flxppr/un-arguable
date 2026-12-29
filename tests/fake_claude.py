"""Speaks Claude Code's stream-json protocol: python fake_claude.py <behaviour> [claude's own flags]"""
import json
import sys
import time
from pathlib import Path

how, turn = sys.argv[1], 0
signed_in = not how.startswith("needs ") or Path(how[6:]).exists()   # looks once, as it starts
for raw in sys.stdin:
    text = json.loads(raw)["message"]["content"]
    turn += 1
    if how == "dies":
        sys.exit(3)
    if how == "slow":
        time.sleep(30)
    if how == "error":
        print(json.dumps({"type": "result", "is_error": True, "result": "usage limit reached"}), flush=True)
        continue
    if not signed_in:
        print(json.dumps({"type": "result", "is_error": True, "result": "Failed to authenticate: this login reached "
                          "its time limit and cannot be renewed. Run `claude auth login` to sign in again"}), flush=True)
        continue
    answer = f"SAY: {text} {turn}"
    print("not json", flush=True)
    for part in (answer[:4], answer[4:]):
        print(json.dumps({"type": "stream_event", "event": {"delta": {"type": "text_delta", "text": part}}}), flush=True)
    print(json.dumps({"type": "result", "is_error": False, "result": answer}), flush=True)
