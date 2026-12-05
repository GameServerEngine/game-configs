# Game knowledge base (AIK-3)
- Request: facts.json for every panel catalog game, schema, checker, index, baseline import, DayZ curated pilot.
- Owner: Claude. Branch: working. Baseline: 4e674d9. Plan: gse-panel docs/plans/AI_KNOWLEDGE_TODO.md (AIK-3).
- 2026-12-04 (UTC) Claude: implemented schema, _tools (check_facts, build_index, import_baseline, mapping.json), 227 facts files, dayz curated, README, ATTRIBUTION. Tested: check_facts.py 0 errors, build_index.py ok.
- Open: Game-Server-Configs has no LICENSE (skipped); BI wiki pages Server Configuration, Startup Parameters, Administration Logs, Central Economy, Error Codes were blocked by Cloudflare, so DayZ scripting/logs details remain unverified; 62 games unmapped; imported meanings are mostly empty.
- Next: owner confirms Game-Server-Configs licence; add the blocked wiki pages by hand; curate Arma 2 OA, CS2, Valheim, Urban Terror, Minecraft, TeamSpeak 3.
