# facts.json schema (version 1)

`facts.schema.json` describes `<game_key>/facts.json`, one file per game in the panel catalog.
The facts are PRIVATE-HOSTING facts about the game's dedicated server: what anyone running it with normal commands
needs (ports, parameters, config files, logs, mods, admin tools). They never describe how GSE does things.

Top level: `schema` (always 1), `game_key`, `name`, `panel_configs` (panel XML file names, without `.inactive`),
`aliases`, `engine`, `steam{server_app_id, client_app_id}`, `platforms`, `official_docs[]`, `ports[]`,
`parameters[]`, `config_files[]`, `logs[]`, `scripting`, `players[]`, `admin[]`, `known_problems[]`, `resources`,
`sources[]`, `updated`. Optional `curated: true` marks a hand-written file (the importer never overwrites its content).

Every section is present, and may be empty. Unknown values are `""` or `null`; they are never guessed.
Each fact has `sources[]` (ids defined in the file's own `sources[]`) and `verified`:

| verified | meaning |
| --- | --- |
| `tested` | seen on a real install (port listening, parameter took effect, log line appears) |
| `two_sources` | two independent sources agree |
| `one_source` | one source only |
| `unverified` | no source yet; whoever reads it must say it is unconfirmed |

Source `kind`: `game_files`, `official`, `linuxgsm`, `amp`, `egg`, `our_incident`. Imported sources carry their
`licence` and the `checked` date. `ports[].offset_from_game_port` is relative to the game port (0 = the game port).

Check with `python3 _tools/check_facts.py`; the checker contains the (small) validator, no packages needed.
