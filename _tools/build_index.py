#!/usr/bin/env python3
"""Write index.json: [{game_key, name, schema, sha256, updated, coverage}] for the panel sync."""
import glob, hashlib, json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LISTS = ["ports", "parameters", "config_files", "logs", "players", "admin", "known_problems"]
LEVELS = ["tested", "two_sources", "one_source", "unverified"]


def coverage(d):
    c = {k: len(d[k]) for k in LISTS}
    c["scripting"] = len(d["scripting"]["files"]) + len(d["scripting"]["common_errors"])
    c["sources"] = len(d["sources"])
    lv = dict.fromkeys(LEVELS, 0)
    items = [x for k in LISTS for x in d[k]] + [d["scripting"], d["resources"]]
    for x in items:
        has = x.get("sources") or x.get("verified") != "unverified"
        if x is d["scripting"] and not (d["scripting"]["files"] or d["scripting"]["common_errors"]): continue
        if x is d["resources"] and not (d["resources"]["notes"] or d["resources"]["ram_mb_min"] or d["resources"]["disk_gb"]): continue
        lv[x.get("verified", "unverified")] += 1
    c["verified"] = lv
    return c


def main():
    out = []
    for f in sorted(glob.glob(os.path.join(ROOT, "*", "facts.json"))):
        raw = open(f, "rb").read(); d = json.loads(raw)
        out.append({"game_key": d["game_key"], "name": d["name"], "schema": d["schema"],
                    "sha256": hashlib.sha256(raw).hexdigest(), "updated": d["updated"], "coverage": coverage(d)})
    with open(os.path.join(ROOT, "index.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1, ensure_ascii=False); fh.write("\n")
    print(f"index.json: {len(out)} games")


if __name__ == "__main__":
    main()
