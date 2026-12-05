# Attribution

The imported baseline in `*/facts.json` uses facts (ports, start parameters, config file paths) read from these
open source projects. Each fact lists the file it came from in its `sources[]`, with licence and checked date.

| Project | Licence | Licence text |
| --- | --- | --- |
| LinuxGSM, GameServerManagers/LinuxGSM, (c) Daniel Gibbs | MIT | https://github.com/GameServerManagers/LinuxGSM/blob/master/LICENSE.md |
| AMPTemplates, CubeCoders/AMPTemplates, (c) CubeCoders Limited | MIT | https://github.com/CubeCoders/AMPTemplates/blob/main/LICENSE |
| GameQ, Austinb/GameQ, copy bundled in the GSE panel (`protocol/GameQ`) | LGPL-3.0 | `protocol/GameQ/LICENSE.lgpl`, https://github.com/Austinb/GameQ |
| LGSL (Live Game Server List), (c) Richard Perry, greycube.com, copy bundled in the GSE panel (`protocol/lgsl`) | GPL-3.0 | header of `lgsl_protocol.php`, https://www.gnu.org/licenses/gpl-3.0.html |
| GameDig, gamedig/node-gamedig, (c) node-gamedig developers | MIT | https://github.com/gamedig/node-gamedig/blob/master/LICENSE |

GameQ, LGSL and GameDig are query libraries. Only facts are taken from them (game ids and names, default game and query
ports, query port offsets, protocol names); no code or text is copied. Each use is a `query_library` source with licence
and checked date.

Ports in the panel game XMLs are GSE port assignments (port blocks per host), not the games' defaults; they are never
used as a source of defaults.

GameServerManagers/Game-Server-Configs is NOT used: the repository has no LICENSE file (GitHub reports none), so
`import_baseline.py` skips it unless `--allow-unlicensed-gsc` is given after the owner has confirmed the licence.

The DayZ file also cites pages of the Bohemia Interactive community wiki and our own observations; for the wiki only
facts and links are kept, no text is copied.
