"""Check code an agent wrote against an index of the library's real API, for the version in use.

Coding agents often call functions that don't exist, use a keyword argument that was renamed, or
use an API that was removed in the version the project pins. Given an API index (what a docs and
source indexer would produce: module -> names -> parameters, with the versions each was added,
renamed or removed), this parses a snippet with Python's ast module and reports, per call:
- unknown_name: attribute or import that the library doesn't have (with a close suggestion);
- unknown_kwarg: keyword argument the function doesn't take (with a suggestion);
- removed / not_yet_added: exists in some version, but not the one pinned;
- renamed: the old name, with the new one to use.
Each finding cites the index entry, so the agent can fetch the right docs instead of guessing."""
import ast, difflib


def vtuple(v):
    return tuple(int(x) for x in v.split("."))


def resolve_aliases(tree, lib):
    aliases = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                if a.name.split(".")[0] == lib:
                    aliases[a.asname or a.name] = a.name
        elif isinstance(node, ast.ImportFrom) and node.module and node.module.split(".")[0] == lib:
            for a in node.names:
                aliases[a.asname or a.name] = f"{node.module}.{a.name}"
    return aliases


def dotted(node):
    parts = []
    while isinstance(node, ast.Attribute):
        parts.append(node.attr); node = node.value
    if isinstance(node, ast.Name):
        parts.append(node.id)
        return ".".join(reversed(parts))
    return None


def check_symbol(full, index, version):
    entry = index["symbols"].get(full)
    if entry is None:
        cands = difflib.get_close_matches(full, list(index["symbols"]), n=1, cutoff=0.8)
        return None, {"kind": "unknown_name", "symbol": full, "suggest": cands[0] if cands else None}
    v = vtuple(version)
    if "renamed_to" in entry and v >= vtuple(entry["renamed_in"]):
        return entry, {"kind": "renamed", "symbol": full, "suggest": entry["renamed_to"], "since": entry["renamed_in"]}
    if "removed_in" in entry and v >= vtuple(entry["removed_in"]):
        return entry, {"kind": "removed", "symbol": full, "since": entry["removed_in"], "suggest": entry.get("replacement")}
    if "added_in" in entry and v < vtuple(entry["added_in"]):
        return entry, {"kind": "not_yet_added", "symbol": full, "since": entry["added_in"]}
    return entry, None


def check(code, index, version):
    tree = ast.parse(code)
    lib = index["library"]
    aliases = resolve_aliases(tree, lib)
    # track instances: client = pl.Client(...) makes client.x resolve to paylib.Client.x
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and isinstance(node.value, ast.Call) and len(node.targets) == 1 \
                and isinstance(node.targets[0], ast.Name):
            name = dotted(node.value.func)
            if name and name.split(".")[0] in aliases:
                head, _, rest = name.partition(".")
                full = aliases[head] + ("." + rest if rest else "")
                if full.split(".")[-1][:1].isupper():
                    aliases[node.targets[0].id] = full
    findings, seen = [], set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module and node.module.split(".")[0] == lib:
            for a in node.names:
                full = f"{node.module}.{a.name}"
                _, f = check_symbol(full, index, version)
                if f and (full, f["kind"]) not in seen:
                    seen.add((full, f["kind"])); findings.append(dict(f, line=node.lineno))
        if not isinstance(node, ast.Call):
            continue
        name = dotted(node.func)
        if not name:
            continue
        head, _, rest = name.partition(".")
        if head not in aliases:
            continue
        full = aliases[head] + ("." + rest if rest else "")
        entry, f = check_symbol(full, index, version)
        if f and (full, f["kind"]) not in seen:
            seen.add((full, f["kind"])); findings.append(dict(f, line=node.lineno))
        if entry and "params" in entry:
            for kw in node.keywords:
                if kw.arg and kw.arg not in entry["params"]:
                    s = difflib.get_close_matches(kw.arg, entry["params"], n=1, cutoff=0.5)
                    hint = entry.get("renamed_params", {}).get(kw.arg)
                    findings.append({"kind": "unknown_kwarg", "symbol": full, "kwarg": kw.arg,
                                     "suggest": hint or (s[0] if s else None), "line": node.lineno})
    for f in findings:
        target = f["symbol"] if f["kind"] == "unknown_kwarg" else (f.get("suggest") or f["symbol"])
        f["doc"] = index["symbols"].get(target, {}).get("doc")
    return sorted(findings, key=lambda f: f["line"])
