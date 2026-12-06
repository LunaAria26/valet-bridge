# AGENTS.md — How we work in this repository

Read this file first, then `PLAN.md`. This project is built by multiple agents in
**one shared working tree**. The rules below exist to prevent lost work.

## Project

**Valet Bridge** — a Gemini-only browser extension and local MCP bridge. It
supports VS Code workspace tools and an optional Microsoft Word target. The
local `v0.1.0` tag predates this branch; the next release version is not set.

- Workspace: `<workspace>`
- Extension folder: `valet-extension/`
- Bridge: `bridge.py` / `bridge.exe`, port **18613** (stream **18614**)
- MCP server: `vscode_mcp.exe` (VS Code workspace tools)
- Original reference (DO NOT MODIFY): `<original-reference-repo>`

## Agents

| Agent | Where | Best at |
|---|---|---|
| **OpenCode** (DeepSeek) | OpenCode app | architecture, core/bridge, cross-file refactors, browser diagnosis, integration |
| **Luna** | VS Code (Copilot); the user's single project agent/owner | implementation, tests, review, local validation, docs, and user-facing acceptance |
| **Claude** | claude.ai | prompt review, selector audit, code review, small bounded fixes |

There is no separate **User** agent role: tasks and acceptance owned by the user
are assigned to Luna. When a check requires desktop interaction unavailable to
Luna, request the user's observation and record it as Luna's acceptance evidence.

## Hard rules

1. **Claim before you edit.** Add a row to `COORDINATION.md` naming the exact files.
   Do not edit a file another agent has claimed.
2. **One writer per file.** If you need a claimed file, ask for a handoff first.
3. **Never run destructive git**: `git reset`, `git checkout -- .`, `git clean`,
   `git stash`, force push. Only Luna, with explicit user approval, or OpenCode
   may do that.
4. **Never delete** `.git`, `PLAN.md`, `AGENTS.md`, `COORDINATION.md`, `STATUS.md`.
5. **Never modify** `<original-reference-repo>`.
6. **No broad formatters** across the repo.
7. **No port changes** without updating all four: `PLAN.md`, `manifest.json` CSP,
   `background.js`, `start.bat`.
8. **No selector guessing.** Change provider DOM selectors only with live evidence
   from the user or a saved fixture in `tests/fixtures/`.
9. **Update `STATUS.md`** after every task (what changed, what was tested, what's next).
10. **Small diffs.** Report files + line ranges. No drive-by rewrites.
11. **Claude sessions are short.** Keep a task under ~10 messages. If it grows,
    write a handoff note and let the next account resume from files.

## Commands

```powershell
# syntax
node --check valet-extension/background.js
node --check valet-extension/core/main.js
node --check valet-extension/core/parser.js
node --check valet-extension/core/config.js
node --check valet-extension/providers/gemini.js
python -m py_compile bridge.py vscode_mcp.py

# run bridge
.\start.bat

# inspect bridge log
Get-Content logs\bridge_debug.log -Tail 40
```

## Testing

- Automated: syntax checks above and the focused test suite.
- Manual: `docs/TESTING.md` checklist. Reloading the unpacked extension and
  checking the live Gemini page require the user's browser interaction.
- The bridge log is the source of truth for tool calls.

## Port coexistence

Another local bridge may use **17613/17614**. Valet Bridge runs on
**18613/18614**. Never start Valet Bridge on 17613. Never kill processes by
image name; free only the PID listening on 18613.

If another extension also injects a bar on `gemini.google.com`, disable its
access to that site or use a separate browser profile to avoid duplicate bars.

## Read order for a new session

1. `AGENTS.md` (this file)
2. `PLAN.md`
3. `COORDINATION.md` (who owns what right now)
4. `STATUS.md` (latest progress and blockers)
5. the files for your claimed task
