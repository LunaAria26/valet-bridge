# COORDINATION — live task claims

Rule: **claim a file before editing it**. Release the claim when done or blocked.
One writer per file. See `AGENTS.md` for the full rules.

## Active claims

| Task | Owner | Status | Files (exclusive) | Since | Notes |
|---|---|---|---|---|---|
| A3–A7 skeleton + ports + branding | OpenCode | DONE | `gemini-extension/**`, `bridge.py`, `start.bat`, `config.json` | 12-03 | syntax checks pass |
| B1–B2 bar anchor + z-index | OpenCode | DONE | `providers/gemini.js`, `overlay.css` | 12-03 | awaiting live test |
| D1 generic VS Code prompt | OpenCode | DONE | `core/config.js` | 12-03 | rebranded, Roblox refs trimmed |

## Queue (unclaimed)

| Task | Suggested owner | Depends on | Notes |
|---|---|---|---|
| B0 DevTools diagnosis | User | — | run `PLAN.md` §11.1 snippet, paste result |
| B3 click test | User | B1–B2 | reload extension, verify Start/dropdown/⋯ |
| C1 selector audit | OpenCode | B3 | needs live DOM or fixture |
| C5 read-path audit (`start.noToolCall`) | Luna | — | brief: `handoff/luna-002-read-audit.md` |
| C4 fixture tests | Luna | B4 | write tests against saved DOM |
| C6 review of C1–C3 | Claude | C1–C3 | small review task |
| D2 prompt review | Claude | D1 | use `handoff/claude-002-prompt.md` |
| D3 parser/prompt alignment | Luna | D1 | check `core/parser.js` |
| F1 README/docs | Luna | E4 | after loop passes |

## Claude account rotation log

| Date | Account | Task | Session ended | Notes |
|---|---|---|---|---|
| — | — | — | — | not started |

## Handoff notes

- (none yet)
