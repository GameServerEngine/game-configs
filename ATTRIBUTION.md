# Attribution

The imported baseline in `*/facts.json` uses facts (ports, start parameters, config file paths) read from these MIT
licensed projects. Each fact lists the file it came from in its `sources[]`, with licence and checked date.

| Project | Licence | Licence text |
| --- | --- | --- |
| LinuxGSM, GameServerManagers/LinuxGSM, (c) Daniel Gibbs | MIT | https://github.com/GameServerManagers/LinuxGSM/blob/master/LICENSE.md |
| AMPTemplates, CubeCoders/AMPTemplates, (c) CubeCoders Limited | MIT | https://github.com/CubeCoders/AMPTemplates/blob/main/LICENSE |

GameServerManagers/Game-Server-Configs is NOT used: the repository has no LICENSE file (GitHub reports none), so
`import_baseline.py` skips it unless `--allow-unlicensed-gsc` is given after the owner has confirmed the licence.

The DayZ file also cites pages of the Bohemia Interactive community wiki and our own observations; for the wiki only
facts and links are kept, no text is copied.
