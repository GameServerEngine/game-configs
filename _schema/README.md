# facts.json schema (version 1)

`facts.schema.json` describes `<game_key>/facts.json`, one file per game in the panel catalog.
The facts are PRIVATE-HOSTING facts about the game's dedicated server: what anyone running it with normal commands
needs (ports, parameters, config files, logs, mods, admin tools). They never describe how GSE does things.

Top level: `schema` (always 1), `game_key`, `name`, `panel_configs` (panel XML file names, without `.inactive`),
`aliases`, `engine`, `steam{server_app_id, client_app_id}`, `platforms`, `official_docs[]`, `ports[]`,
`query{}`, `parameters[]`, `config_files[]`, `logs[]`, `scripting`, `players[]`, `admin[]`, `known_problems[]`, `resources`,
`sources[]`, `updated`. Optional `query` (below) and `curated: true` marks a hand-written file (the importer never overwrites its content).

`query` (optional): how the game's server is queried and the library defaults: `gameq_protocol`, `lgsl_type`, `gamedig_id`
(`""` when the library has no entry), `query_protocol` (GameQ, else GameDig, else LGSL protocol name), `default_query_port`,
`query_offset` (query port minus game port; `null` unknown), `seen` (per source id: that library's `game_port`,
`query_port`, `offset`, `protocol`, so disagreements can be listed), `sources[]`, `verified`. The value is the one two or
more libraries agree on; with no majority it stays `null`. Ports in the panel XMLs are GSE port assignments, not game defaults.

Every section is present, and may be empty. Unknown values are `""` or `null`; they are never guessed.
Each fact has `sources[]` (ids defined in the file's own `sources[]`) and `verified`:

| verified | meaning |
| --- | --- |
| `tested` | seen on a real install (port listening, parameter took effect, log line appears) |
| `two_sources` | two independent sources agree |
| `one_source` | one source only |
| `unverified` | no source yet; whoever reads it must say it is unconfirmed |

Source `kind`: `game_files`, `official`, `linuxgsm`, `amp`, `egg`, `our_incident`, `query_library` (GameQ, LGSL, GameDig). Imported sources carry their
`licence` and the `checked` date. `ports[].offset_from_game_port` is relative to the game port (0 = the game port).

Check with `python3 _tools/check_facts.py`; the checker contains the (small) validator, no packages needed.
