# AGENTS.md — How we work in this repository

Read this file first, then `PLAN.md`. This project is built by multiple agents in
**one shared working tree**. The rules below exist to prevent lost work.

## Project

**Valet Bridge** — a Gemini-only browser extension and local MCP bridge, derived
from snapgentV3. It supports VS Code workspace tools and an optional Microsoft
Word target. The local `v0.1.0` tag predates this branch; the next release
version is not set.

- Workspace: `<workspace>`
- Extension folder: `gemini-extension/`
- Bridge: `bridge.py` / `bridge.exe`, port **18613** (stream **18614**)
- MCP server: `vscode_mcp.exe` (VS Code workspace tools)
- Original reference (DO NOT MODIFY): `<original-reference-repo>`

## Agents

| Agent | Where | Best at |
|---|---|---|
| **OpenCode** (DeepSeek) | OpenCode app | architecture, core/bridge, cross-file refactors, browser diagnosis, integration |
| **Luna** (GPT) | VS Code (Copilot) | tests, review, targeted refactors, running checks, docs |
| **Claude** | claude.ai via snapgent | prompt review, selector audit, code review, small bounded fixes |
| **User** | human | reload extension, run DevTools snippets, switch Claude accounts, final acceptance |

## Hard rules

1. **Claim before you edit.** Add a row to `COORDINATION.md` naming the exact files.
   Do not edit a file another agent has claimed.
2. **One writer per file.** If you need a claimed file, ask for a handoff first.
3. **Never run destructive git**: `git reset`, `git checkout -- .`, `git clean`,
   `git stash`, force push. Only the user or OpenCode may do that, on request.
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
node --check gemini-extension/background.js
node --check gemini-extension/core/main.js
node --check gemini-extension/core/parser.js
node --check gemini-extension/core/config.js
node --check gemini-extension/providers/gemini.js
python -m py_compile bridge.py vscode_mcp.py

# run bridge
.\start.bat

# inspect bridge log
Get-Content logs\bridge_debug.log -Tail 40
```

## Testing

- Automated: syntax checks above; adapt the old snapgent smoke tests before using.
- Manual: `docs/TESTING.md` checklist. Only the user can reload the unpacked
  extension and see the Gemini page.
- The bridge log is the source of truth for tool calls.

## Coexistence with snapgent

snapgent (for Claude) runs on **17613/17614**. Gemini Connector runs on
**18613/18614**. Never start ours on 17613. Never kill processes by image name;
free only the PID listening on 18613.

snapgent also injects on `gemini.google.com`. Avoid two bars: in
`chrome://extensions` → snapgent → Details → Site access, remove
`gemini.google.com` (keep `claude.ai`), or use a separate browser profile.

## Read order for a new session

1. `AGENTS.md` (this file)
2. `PLAN.md`
3. `COORDINATION.md` (who owns what right now)
4. `STATUS.md` (latest progress and blockers)
5. the files for your claimed task
