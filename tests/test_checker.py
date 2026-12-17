import json
from checker import check

I = json.load(open("data/api_index.json"))
CODE = open("data/agent_snippet.py").read()

def kinds(version):
    return {(f["kind"], f["symbol"].split(".")[-1], f.get("kwarg")) for f in check(CODE, I, version)}

def test_unknown_kwargs_with_hints():
    fs = [f for f in check(CODE, I, "2.3.0") if f["kind"] == "unknown_kwarg"]
    hints = {f["kwarg"]: f["suggest"] for f in fs}
    assert hints == {"retries": "max_retries", "cust": "customer", "idempotencyKey": "idempotency_key"}

def test_unknown_method_flagged():
    assert ("unknown_name", "create_partial", None) in kinds("2.3.0")

def test_version_specific():
    old, new = kinds("1.8.0"), kinds("2.3.0")
    assert ("not_yet_added", "confirm", None) in old and ("not_yet_added", "confirm", None) not in new
    assert ("removed", "capture_all", None) in new and ("removed", "capture_all", None) not in old
    assert ("renamed", "verify", None) in new and ("renamed", "verify", None) not in old

def test_clean_code_has_no_findings():
    ok = "import paylib\nc = paylib.Client(api_key='k')\nc.charges.list(limit=10)\n"
    assert check(ok, I, "2.3.0") == []
