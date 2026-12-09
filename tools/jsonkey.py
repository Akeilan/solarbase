#!/usr/bin/env python3
"""jsonkey.py FILE get KEY.PATH | set KEY.PATH JSONVALUE | del KEY.PATH
Small JSON edits for app settings files (written atomically)."""
import json, os, sys
f, cmd, path = sys.argv[1:4]
data = json.load(open(f)) if os.path.exists(f) else {}
keys = path.split(".")
node = data
for k in keys[:-1]:
    node = node.setdefault(k, {})
if cmd == "get":
    v = node.get(keys[-1])
    print(json.dumps(v) if v is not None else "")
    sys.exit(0)
if cmd == "set":
    node[keys[-1]] = json.loads(sys.argv[4])
elif cmd == "del":
    node.pop(keys[-1], None)
tmp = f + ".tmp"
with open(tmp, "w") as o:
    json.dump(data, o, indent=2)
os.replace(tmp, f)
