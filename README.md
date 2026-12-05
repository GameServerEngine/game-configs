# GSE game configs

Default configuration and install files for the GameServer Engine (GSE) panel, one folder per game.
The folder name is the game's config name in the panel (`modules/config_games/server_configs/<name>.xml`).

    <game>/<path from the game's gamefiles folder>/<file>

A game's install step downloads what it needs by name:

    wget -q -O serverconfig.xml https://raw.githubusercontent.com/GameServerEngine/game-configs/main/<game>/<file>

Rules for the files here:
- Each file is the game's own recommended default, with only what the panel needs changed.
- Values the panel sets itself (name, ports, passwords, player count, data folder) are left at the game's normal
  defaults; the game's `replace_texts` rules overwrite them at install and on every config save.
- No passwords or customer data.

## Games

| Folder | File | Game version checked |
| --- | --- | --- |
| `7daystodie` | `serverconfig.xml` | V 3.4.0 (b10) |
| `dayz` | `DZSALModServer.exe` | build pinned by `dayz.xml` (DZSALModServer repo, commit 222f434) |
| `dayz_epoch_mod` | `cfg/server.cfg`, `cfg/basic.cfg`, `bec/Config/scheduler.xml` | from game server 50; passwords blanked |

## Knowledge (facts.json)

Besides the config files, every game in the panel catalog has `<game_key>/facts.json`: machine-readable
private-hosting facts about the game's dedicated server (ports, start parameters, config files and their settings,
logs, scripting, player problems, admin tools, known problems, resources). Format: `_schema/README.md`.
`index.json` lists every file with its sha256 so a consumer can sync only what changed.

Every fact carries `sources[]` and a `verified` level: `tested` (seen on a real install), `two_sources`,
`one_source`, or `unverified` (no source yet: say so when using it). Files with `"curated": true` are hand-written
and never overwritten by the importer.

    python3 _tools/import_baseline.py   # clone LinuxGSM / AMPTemplates (MIT) into /tmp, map names, write baseline facts
    python3 _tools/check_facts.py       # validate schema, source ids, missing games; compare ports with the panel XML
    python3 _tools/build_index.py       # rewrite index.json

`_tools/mapping.json` maps each game_key to its LinuxGSM shortname and AMP template; correct it by hand and set
`"manual": true` so the importer keeps your entry. Third-party licences: `ATTRIBUTION.md`.

To correct a fact: edit `<game_key>/facts.json`, add the source (official page, game file, log line) to `sources[]`,
reference its id in the fact, set `verified`, and set `"curated": true` on the file so the importer keeps it.
Run `check_facts.py` before the pull request. Never put passwords, keys or customer data in a facts file.
