#!/usr/bin/env python3
"""Validate <game_key>/facts.json files (stdlib only).

Checks: JSON schema (small built-in validator), every sources[] id exists, every panel XML has a facts file,
that query-library sources disagree with each other (warnings), and that GameQ/LGSL protocols named by a panel XML
exist in those libraries (warnings). Panel XML ports are GSE assignments, not game defaults, so they are not compared.
Exit code 1 on errors, warnings never fail.
Usage: check_facts.py [--panel DIR] [--verbose]
"""
import glob, json, os, re, sys
import xml.etree.ElementTree as ET
from import_baseline import GameQ, LGSL

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PANEL = "/home/dev/projects/gse-panel/modules/config_games/server_configs"


def check_type(v, t):
    return {"string": isinstance(v, str), "integer": isinstance(v, int) and not isinstance(v, bool),
            "number": isinstance(v, (int, float)) and not isinstance(v, bool), "boolean": isinstance(v, bool),
            "array": isinstance(v, list), "object": isinstance(v, dict), "null": v is None}[t]


def validate(v, s, path, errs):
    """Supports: type (str|list), const, enum, pattern, properties, required, additionalProperties:false, items."""
    if "const" in s and v != s["const"]:
        errs.append(f"{path}: must be {s['const']!r}"); return
    if "enum" in s and v not in s["enum"]:
        errs.append(f"{path}: {v!r} not in {s['enum']}"); return
    if "type" in s:
        ts = s["type"] if isinstance(s["type"], list) else [s["type"]]
        if not any(check_type(v, t) for t in ts):
            errs.append(f"{path}: expected {'/'.join(ts)}, got {type(v).__name__}"); return
    if isinstance(v, str) and "pattern" in s and not re.search(s["pattern"], v):
        errs.append(f"{path}: {v!r} does not match {s['pattern']}")
    if isinstance(v, dict):
        for r in s.get("required", []):
            if r not in v: errs.append(f"{path}: missing '{r}'")
        props = s.get("properties", {})
        for k, x in v.items():
            if k in props: validate(x, props[k], f"{path}.{k}", errs)
            elif s.get("additionalProperties") is False: errs.append(f"{path}: unknown key '{k}'")
    if isinstance(v, list) and "items" in s:
        for i, x in enumerate(v): validate(x, s["items"], f"{path}[{i}]", errs)


def collect_sources(d):
    """yield (path, ids) for every sources list in the document"""
    def walk(o, p):
        if isinstance(o, dict):
            for k, x in o.items():
                if k == "sources" and p != "" and isinstance(x, list): yield p + ".sources", x
                elif k != "sources": yield from walk(x, f"{p}.{k}" if p else k)
        elif isinstance(o, list):
            for i, x in enumerate(o): yield from walk(x, f"{p}[{i}]")
    yield from walk(d, "")


def panel_protocols(path):
    """-> (game_key, gameq name, lgsl name) from a panel XML. Ports in the XML are GSE assignments: not compared."""
    r = ET.parse(path).getroot()
    return ((r.findtext("game_key") or "").strip(), (r.findtext("gameq_query_name") or "").strip(),
            (r.findtext("lgsl_query_name") or "").strip())


def disagreements(key, q):
    """warn when the query libraries disagree on a game's default game port, query port or query offset"""
    out = []
    for field, label in (("game_port", "default port"), ("query_port", "default query port"), ("offset", "query offset")):
        by = {}
        for sid, v in q["seen"].items():
            if v[field] is not None: by.setdefault(v[field], []).append(sid)
        if len(by) > 1:
            out.append(f"{key}: sources disagree on {label}: " + "; ".join(f"{', '.join(s)} say {v}" for v, s in sorted(by.items())))
    return out


def main():
    panel = PANEL
    if "--panel" in sys.argv: panel = sys.argv[sys.argv.index("--panel") + 1]
    verbose = "--verbose" in sys.argv
    schema = json.load(open(os.path.join(ROOT, "_schema", "facts.schema.json")))
    errors, warns, keys = [], [], {}
    for f in sorted(glob.glob(os.path.join(ROOT, "*", "facts.json"))):
        rel = os.path.relpath(f, ROOT); folder = rel.split(os.sep)[0]
        try: d = json.load(open(f, encoding="utf-8"))
        except Exception as e: errors.append(f"{rel}: invalid JSON: {e}"); continue
        errs = []; validate(d, schema, "$", errs)
        errors += [f"{rel}: {e}" for e in errs]
        if errs: continue
        if d["game_key"] != folder: errors.append(f"{rel}: game_key '{d['game_key']}' != folder")
        ids = [s["id"] for s in d["sources"]]
        if len(ids) != len(set(ids)): errors.append(f"{rel}: duplicate source ids")
        for p, lst in collect_sources(d):
            for i in lst:
                if i not in ids: errors.append(f"{rel}: {p}: unknown source id '{i}'")
        keys[d["game_key"]] = d
    # panel XMLs
    missing = []
    gq, lg = GameQ(), LGSL()
    for x in sorted(glob.glob(os.path.join(panel, "*.xml*"))):
        base = os.path.basename(x)
        try: key, gname, lname = panel_protocols(x)
        except Exception as e: warns.append(f"{base}: XML unreadable: {e}"); continue
        key = key or base.split(".xml")[0]
        if gname and gname not in gq.by_name: warns.append(f"{key}: {base} names GameQ protocol '{gname}', not in GameQ")
        if lname and lname not in lg.codes: warns.append(f"{key}: {base} names LGSL type '{lname}', not in LGSL")
        if key not in keys: missing.append(f"{base} (game_key {key})")
    for key, d in sorted(keys.items()):
        if d.get("query"): warns += disagreements(key, d["query"])
    for m in missing: errors.append(f"no facts file for panel XML {m}")
    for e in errors: print("ERROR", e)
    for w in warns[: (None if verbose else 20)]: print("WARN ", w)
    if len(warns) > 20 and not verbose: print(f"WARN  ... {len(warns) - 20} more warnings (--verbose)")
    print(f"{len(keys)} facts files, {len(errors)} errors, {len(warns)} warnings, {len(missing)} panel XMLs without facts")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
