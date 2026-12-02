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
