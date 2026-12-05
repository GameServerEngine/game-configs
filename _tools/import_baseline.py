#!/usr/bin/env python3
"""Baseline import of game facts for every panel catalog game.

Sources (shallow-cloned into /tmp/gse-knowledge-src, only used when their LICENSE file is MIT):
  GameServerManagers/LinuxGSM, GameServerManagers/Game-Server-Configs, CubeCoders/AMPTemplates.
A value found in two sources is `two_sources`, in one `one_source`. Nothing is invented; empty sections stay empty.
Files with `"curated": true` are never rewritten, they only get missing sources appended.
`_tools/mapping.json` (game_key -> linuxgsm shortname, amp template, notes) can be corrected by hand: an entry with
`"manual": true` is kept as is; other entries are recomputed from names on every run.

Usage: import_baseline.py [--panel DIR] [--src DIR] [--no-clone] [--allow-unlicensed-gsc]
"""
import csv, datetime, glob, json, os, re, subprocess, sys
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PANEL = "/home/dev/projects/gse-panel/modules/config_games/server_configs"
SRC = "/tmp/gse-knowledge-src"
TODAY = datetime.date.today().isoformat()
REPOS = {"lgsm": "GameServerManagers/LinuxGSM", "gsc": "GameServerManagers/Game-Server-Configs",
         "amp": "CubeCoders/AMPTemplates"}
SECTIONS = ["ports", "parameters", "config_files", "logs"]


def arg(name, default=None):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default


# ---------------------------------------------------------------- sources
def get_repos(src, clone):
    """-> {id: dir or None}, {id: licence label}"""
    dirs, lic = {}, {}
    for k, r in REPOS.items():
        d = os.path.join(src, os.path.basename(r))
        if clone and not os.path.isdir(d):
            subprocess.run(["git", "clone", "-q", "--depth", "1", f"https://github.com/{r}.git", d], check=False)
        dirs[k] = d if os.path.isdir(d) else None
        text = ""
        for n in ("LICENSE", "LICENSE.md", "LICENSE.txt", "COPYING"):
            p = os.path.join(d, n)
            if os.path.isfile(p): text = open(p, errors="replace").read(); break
        lic[k] = "MIT" if re.search(r"\bMIT License\b", text, re.I) else ""
        if dirs[k] and not lic[k]:
            print(f"NOTE {r}: no MIT LICENSE file found, source skipped"
                  + (" (--allow-unlicensed-gsc given)" if k == "gsc" and "--allow-unlicensed-gsc" in sys.argv else ""))
            if k == "gsc" and "--allow-unlicensed-gsc" in sys.argv: lic[k] = "unknown (no LICENSE file; used on owner's instruction)"
            else: dirs[k] = None
    return dirs, lic


def norm(s):
    s = s.lower()
    s = re.sub(r"\b(dedicated|server|the|game)\b", " ", s)
    return re.sub(r"[^a-z0-9]", "", s)


def read(p):
    try: return open(p, encoding="utf-8", errors="replace").read()
    except OSError: return ""


# ---------------------------------------------------------------- panel
def load_panel(panel):
    games = {}
    for f in sorted(glob.glob(os.path.join(panel, "*.xml*"))):
        base = os.path.basename(f)
        try: r = ET.parse(f).getroot()
        except Exception as e: print("WARN unreadable", base, e); continue
        key = (r.findtext("game_key") or base.split(".xml")[0]).strip()
        plats = [c.tag for c in (r.find("os") if r.find("os") is not None else []) if c.tag in ("windows", "linux")]
        games[key] = {"name": (r.findtext("game_name") or key).strip(), "file": re.sub(r"\.inactive$", "", base),
                      "platforms": sorted(set(plats))}
    return games


# ---------------------------------------------------------------- LinuxGSM
class LGSM:
    def __init__(self, d):
        self.d = d; self.rows = {}
        for r in csv.DictReader(open(os.path.join(d, "lgsm/data/serverlist.csv"))): self.rows[r["shortname"]] = r
        self.msgs = self.dispatch("lgsm/modules/info_messages.sh", "fn_info_messages_")
        self.info = self.dispatch("lgsm/modules/info_game.sh", "fn_info_game_")
        self.infotext = read(os.path.join(d, "lgsm/modules/info_game.sh"))
        self.msgtext = read(os.path.join(d, "lgsm/modules/info_messages.sh"))

    def dispatch(self, rel, prefix):
        """shortname -> function name, from `elif [ "${shortname}" == "x" ]...; then fn_prefixNAME` chains"""
        out, pend = {}, []
        for line in read(os.path.join(self.d, rel)).splitlines():
            if "${shortname}" in line and "then" in line.split("#")[0]:
                pend += re.findall(r'"\$\{shortname\}"\s*==\s*"([^"]+)"', line)
            elif pend and line.strip().startswith(prefix):
                for s in pend: out[s] = line.strip().split()[0]
                pend = []
            elif pend and not line.strip().startswith(("if", "elif")) and "then" not in line:
                pend = []
        return out

    def cfg(self, short):
        name = self.rows[short]["gameservername"]
        v = {}
        for line in read(os.path.join(self.d, "lgsm/config-default/config-lgsm", name, "_default.cfg")).splitlines():
            m = re.match(r'^([a-z_0-9]+)="(.*)"\s*(#.*)?$', line)
            if m: v[m.group(1)] = m.group(2)
        return name, v

    @staticmethod
    def sub(s, v, depth=3):
        for _ in range(depth):
            s = re.sub(r"\$\{(\w+)\}", lambda m: v.get(m.group(1), m.group(0)), s)
        return s

    def facts(self, short, srcid):
        name, v = self.cfg(short)
        if not v: return None
        v = dict(v); v["selfname"] = name; v["serverfiles"] = ""; v["ip"] = v.get("ip", "")
        out = {"ports": [], "parameters": [], "config_files": [], "logs": [], "steam_server": None,
               "steam_client": None, "engine": v.get("engine", ""), "name": self.rows[short]["gamename"]}
        if v.get("appid", "").isdigit(): out["steam_server"] = int(v["appid"])
        sp = v.get("startparameters", "")
        # derived ports defined in info_game.sh function: var="$((port + N))"
        derived = {}
        fn = self.info.get(short)
        if fn:
            body = self.infotext.split(fn + "() {", 1)[-1].split("\n}\n", 1)[0]
            for m in re.finditer(r'^\s*(\w+)="\$\(\((\w+)\s*([+-])\s*(\d+)\)\)"', body, re.M):
                derived[m.group(1)] = (m.group(2), int(m.group(4)) * (1 if m.group(3) == "+" else -1))
            for m in re.finditer(r'^\s*(\w+)="\$\{(\w+)(?::-[^}]*)?\}"', body, re.M):
                if m.group(1) != m.group(2) and m.group(1).endswith("port"): derived.setdefault(m.group(1), (m.group(2), 0))
        gp = v.get("port", "")
        gport = int(gp) if gp.isdigit() else None
        ents = []
        fn = self.msgs.get(short)
        if fn:
            body = self.msgtext.split(fn + "() {", 1)[-1].split("\n}\n", 1)[0]
            ents = [(m.group(1), m.group(2), m.group(3)) for m in
                    re.finditer(r'fn_port\s+"([^"]+)"\s+(\w+)\s+(\w+)', body) if m.group(1) != "header"]
        if not ents:
            ents = [(k, k, "") for k in v if k.endswith("port") and v[k].isdigit()]
        for label, var, proto in ents:
            val, off = v.get(var, ""), None
            if val.isdigit(): port = int(val)
            elif var in derived and derived[var][0] == "port" and gport is not None:
                off = derived[var][1]; port = gport + off
            else: port = None
            if port is not None and gport is not None: off = port - gport
            if off is not None and abs(off) > 20: off = None
            tok = re.search(r"(\S+)\s+\$\{%s\}" % var, sp) or re.search(r"(\S+=)\$\{%s\}" % var, sp)
            setby = ""
            if tok: setby = "start parameter " + tok.group(1).rstrip("=")
            out["ports"].append({"port": port, "protocol": proto.lower() if proto.lower() in ("tcp", "udp") else "unknown",
                                 "purpose": label, "offset_from_game_port": off, "set_by": setby, "notes": ""})
        out["parameters"] = parse_params(sp, lambda s: self.sub(s, v))
        cfgdir = self.sub(v.get("servercfgdir", ""), {**v, "systemdir": self.sub(v.get("systemdir", ""), v)}).strip("/")
        cname = v.get("servercfgdefault") or ""
        if cname and "${" not in cfgdir:
            out["config_files"].append({"path": "/".join(x for x in (cfgdir, cname) if x), "purpose": "Main server configuration",
                                        "settings": []})
        gl = self.sub(v.get("gamelogdir", ""), {**v, "systemdir": self.sub(v.get("systemdir", ""), v)}).strip("/")
        if gl and "${" not in gl:
            out["logs"].append({"path": gl, "purpose": "Game log folder", "patterns": []})
        return out


def tokens(s):
    return re.findall(r'"[^"]*"|\'[^\']*\'|\S+', s)


def parse_params(sp, sub):
    """start-parameter string -> [{name, meaning, example, default}]"""
    out, cur = [], None
    for t in tokens(sp):
        if t.startswith(("-", "+")) and not re.fullmatch(r"-?\d+", t):
            name = re.split(r"[=:]", t, 1)[0]
            cur = {"name": name, "meaning": "", "example": sub(t), "default": sub(t.split("=", 1)[1]) if "=" in t else ""}
            out.append(cur)
        elif cur is not None and cur["example"].count(" ") < 1 and "=" not in cur["example"]:
            cur["example"] += " " + sub(t); cur["default"] = sub(t)
        elif cur is None:
            cur = {"name": t.split("=")[0], "meaning": "", "example": sub(t), "default": ""}; out.append(cur)
    for p in out:
        for k in ("example", "default"):
            p[k] = re.sub(r"\$\{\w+\}", "", p[k]).strip() if "${" in p[k] else p[k]
        if re.fullmatch(r"[+-]?\{\{.*\}\}|\{\{.*\}\}", p["name"]) or not p["name"]: p["name"] = ""
    return [p for p in out if p["name"] and "{{" not in p["name"] and p["name"] not in ("-", "+")]


# ---------------------------------------------------------------- AMP
class AMP:
    def __init__(self, d):
        self.d = d; self.names = {}
        for f in sorted(glob.glob(os.path.join(d, "*.kvp"))):
            stem = os.path.basename(f)[:-4]; kv = self.kvp(f)
            self.names[stem] = kv.get("Meta.DisplayName", stem)

    @staticmethod
    def kvp(f):
        kv = {}
        for line in read(f).splitlines():
            if "=" in line and not line.startswith("#"):
                k, v = line.split("=", 1); kv[k.strip()] = v.strip()
        return kv

    def jload(self, name):
        try: return json.loads(read(os.path.join(self.d, name)))
        except ValueError: return []

    def facts(self, stem):
        kv = self.kvp(os.path.join(self.d, stem + ".kvp"))
        if not kv: return None
        out = {"ports": [], "parameters": [], "config_files": [], "logs": [], "steam_server": None, "steam_client": None,
               "engine": "", "name": kv.get("Meta.DisplayName", stem)}
        env = {}
        try: env = json.loads(kv.get("App.EnvironmentVariables", "{}"))
        except ValueError: pass
        if str(env.get("SteamAppId", "")).isdigit(): out["steam_client"] = int(env["SteamAppId"])
        base = kv.get("App.BaseDirectory", "").strip("./").strip("/")
        m = re.search(r"(?:^|/)(\d+)$", base)
        if m: out["steam_server"] = int(m.group(1))
        ports = self.jload(stem + "ports.json")
        gp = next((p for p in ports if isinstance(p, dict) and p.get("Ref") == "GamePort"), None) \
            or next((p for p in ports if isinstance(p, dict) and isinstance(p.get("Port"), int)), None)
        gport = gp["Port"] if gp and isinstance(gp.get("Port"), int) else None

        def add(p, off):
            proto = {"UDP": "udp", "TCP": "tcp", "Both": "tcp+udp"}.get(p.get("Protocol"), "unknown")
            out["ports"].append({"port": p.get("Port") if isinstance(p.get("Port"), int) else None, "protocol": proto,
                                 "purpose": p.get("Name", ""), "offset_from_game_port": off, "set_by": "",
                                 "notes": p.get("Description", "")})
        for p in ports:
            if not isinstance(p, dict): continue
            d = p["Port"] - gport if gport is not None and isinstance(p.get("Port"), int) else None
            add(p, 0 if p is gp else (d if d is not None and abs(d) <= 20 else None))
            for c in p.get("ChildPorts", []) or []:
                add(c, c.get("Offset") if p is gp else None)
        for key in ("App.CommandLineArgs", "App.LinuxCommandLineArgs", "App.WindowsCommandLineArgs"):
            args = re.sub(r"\{\{[^}]*\}\}", "", kv.get(key, ""))
            out["parameters"] += parse_params(args, lambda s: s)
        fmt = kv.get("App.CommandLineParameterFormat", "").strip('"')
        for f in self.jload(stem + "config.json"):
            if isinstance(f, dict) and f.get("IncludeInCommandLine") and f.get("ParamFieldName"):
                n = f["ParamFieldName"]
                name = ("-" + n) if f.get("IsFlagArgument") or not fmt else fmt.replace("{0}", n).replace("{1}", "").strip(" =")
                out["parameters"].append({"name": name, "meaning": re.sub(r"\s+", " ", f.get("Description", "")).strip(),
                                          "example": "", "default": str(f.get("DefaultValue", "") or "")})
        for c in self.jload(stem + "metaconfig.json"):
            if not isinstance(c, dict) or not c.get("ConfigFile"): continue
            path = c["ConfigFile"].lstrip("./").replace("\\", "/")
            keys = []
            for sub in c.get("Subsections", []) or []:
                keys += [{"key": k, "meaning": "", "default": "", "range": ""} for k in (sub.get("SettingMappings") or {})]
            out["config_files"].append({"path": path, "purpose": "Server configuration", "settings": keys})
        return out


# ---------------------------------------------------------------- merge
def merge(items):
    """items: [(srcid, facts)] -> merged sections with sources/verified"""
    out = {s: [] for s in SECTIONS}
    cls = lambda x: "query" if "query" in x["purpose"].lower() else "other"
    keyf = {"ports": lambda x: ("p", x["port"], cls(x)) if x["port"] is not None else ("n", x["purpose"].lower()),
            "parameters": lambda x: x["name"].lower().lstrip("-+"),
            "config_files": lambda x: x["path"].lower(), "logs": lambda x: x["path"].lower()}
    for sec in SECTIONS:
        idx = {}
        for sid, f in items:
            for e in f[sec]:
                k = keyf[sec](e)
                if k in idx:
                    t = idx[k]
                    if sid not in t["sources"]: t["sources"].append(sid)
                    for fld, val in e.items():
                        if fld == "settings":
                            have = {s["key"] for s in t["settings"]}
                            t["settings"] += [s for s in val if s["key"] not in have]
                        elif not t.get(fld) and val not in (None, "", []): t[fld] = val
                else:
                    t = dict(e); t["sources"] = [sid]; idx[k] = t; out[sec].append(t)
        for t in out[sec]:
            t["verified"] = "two_sources" if len(t["sources"]) >= 2 else "one_source"
    return out


# ---------------------------------------------------------------- main
def main():
    panel, src = arg("--panel", PANEL), arg("--src", SRC)
    os.makedirs(src, exist_ok=True)
    dirs, lic = get_repos(src, "--no-clone" not in sys.argv)
    games = load_panel(panel)
    lg = LGSM(dirs["lgsm"]) if dirs["lgsm"] else None
    amp = AMP(dirs["amp"]) if dirs["amp"] else None
    mpath = os.path.join(ROOT, "_tools", "mapping.json")
    old = json.load(open(mpath)) if os.path.exists(mpath) else {}
    lgn = {}
    if lg:
        for s, r in lg.rows.items():
            for k in (norm(r["gamename"]), norm(r["gameservername"]), norm(s)): lgn.setdefault(k, s)
    ampn = {}
    if amp:
        for stem, dn in amp.names.items():
            for k in (norm(stem), norm(dn)): ampn.setdefault(k, stem)
    mapping = {}
    for key, g in sorted(games.items()):
        m = old.get(key)
        if m and m.get("manual"): mapping[key] = m; continue
        ls = lgn.get(norm(g["name"])) or lgn.get(norm(key)) if lg else None
        at = ampn.get(norm(key)) or ampn.get(norm(g["name"])) if amp else None
        mapping[key] = {"linuxgsm": ls, "amp": at, "notes": "automatic match by name" if (ls or at) else "no match found",
                        "manual": False}
    json.dump(mapping, open(mpath, "w"), indent=1, sort_keys=True); open(mpath, "a").write("\n")

    stats = {"games": 0, "curated": 0}
    for key, g in sorted(games.items()):
        m = mapping[key]; items, srcs, meta = [], [], {}
        for kind, sid_p, name, loader in (("linuxgsm", "linuxgsm-", m.get("linuxgsm"), lambda n: lg.facts(n, "")),
                                          ("amp", "amp-", m.get("amp"), lambda n: amp.facts(n))):
            if not name or not (lg if kind == "linuxgsm" else amp): continue
            f = loader(name)
            if not f: continue
            sid = sid_p + name
            if kind == "linuxgsm":
                gsn = lg.rows[name]["gameservername"]
                url = f"https://github.com/GameServerManagers/LinuxGSM/blob/master/lgsm/config-default/config-lgsm/{gsn}/_default.cfg"
                title = f"LinuxGSM {gsn} default config and info scripts"; lc = lic["lgsm"]
            else:
                url = f"https://github.com/CubeCoders/AMPTemplates/blob/main/{name}.kvp"
                title = f"CubeCoders AMP template {name}"; lc = lic["amp"]
            srcs.append({"id": sid, "title": title, "url": url, "kind": kind, "licence": lc, "checked": TODAY})
            items.append((sid, f)); meta[kind] = f
        merged = merge(items)
        path = os.path.join(ROOT, key, "facts.json")
        if os.path.exists(path):
            cur = json.load(open(path))
            if cur.get("curated"):
                have = {s["id"] for s in cur["sources"]}
                new = [s for s in srcs if s["id"] not in have]
                if new:
                    cur["sources"] += new
                    json.dump(cur, open(path, "w"), indent=1, ensure_ascii=False); open(path, "a").write("\n")
                stats["curated"] += 1; continue
        engine = next((f["engine"] for f in meta.values() if f["engine"]), "")
        ss = [f["steam_server"] for f in meta.values() if f["steam_server"]]
        sc = [f["steam_client"] for f in meta.values() if f["steam_client"]]
        d = {"schema": 1, "game_key": key, "name": g["name"], "panel_configs": [g["file"]], "aliases": [],
             "engine": engine, "steam": {"server_app_id": ss[0] if ss else None, "client_app_id": sc[0] if sc else None},
             "platforms": g["platforms"], "official_docs": [], "ports": merged["ports"], "parameters": merged["parameters"],
             "config_files": merged["config_files"], "logs": merged["logs"],
             "scripting": {"languages": [], "files": [], "finding_errors": "", "common_errors": [], "sources": [], "verified": "unverified"},
             "players": [], "admin": [], "known_problems": [],
             "resources": {"ram_mb_min": None, "disk_gb": None, "notes": "", "sources": [], "verified": "unverified"},
             "sources": srcs, "updated": TODAY}
        os.makedirs(os.path.dirname(path), exist_ok=True)
        json.dump(d, open(path, "w"), indent=1, ensure_ascii=False); open(path, "a").write("\n")
        stats["games"] += 1
    print(f"imported {stats['games']} games, kept {stats['curated']} curated; mapping written to {mpath}")
    nm = [k for k, m in mapping.items() if not m.get("linuxgsm") and not m.get("amp")]
    print(f"{len(nm)} games without any mapping: {' '.join(nm)}")


if __name__ == "__main__":
    main()
