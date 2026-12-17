import json
from checker import check
index = json.load(open("data/api_index.json"))
code = open("data/agent_snippet.py").read()
for version in ["1.8.0", "2.3.0"]:
    found = check(code, index, version)
    print(f"--- against paylib {version}: {len(found)} problem(s)")
    for f in found:
        what = f"{f['symbol']}({f['kwarg']}=)" if f["kind"] == "unknown_kwarg" else f["symbol"]
        extra = f" -> use {f['suggest']}" if f.get("suggest") else ""
        since = f" (since {f['since']})" if f.get("since") else ""
        print(f"  line {f['line']}: {f['kind']:14} {what}{since}{extra}" + (f"  [{f['doc']}]" if f["doc"] else ""))
