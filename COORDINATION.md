# COORDINATION — live task claims

Rule: **claim a file before editing it**. Release the claim when done or blocked.
One writer per file. See `AGENTS.md` for the full rules.

## Active claims

| Task | Owner | Status | Files (exclusive) | Since | Notes |
|---|---|---|---|---|---|
| A3–A7 skeleton + ports + branding | OpenCode | DONE | `gemini-extension/**`, `bridge.py`, `start.bat`, `config.json` | 12-03 | syntax checks pass |
| B1–B2 bar anchor + z-index | OpenCode | DONE | `providers/gemini.js`, `overlay.css` | 12-03 | awaiting live test |
| D1 generic VS Code prompt | OpenCode | DONE | `core/config.js` | 12-03 | rebranded, Roblox refs trimmed |
| C5 read-path audit + D3 prompt/parser audit | Luna | DONE | `COORDINATION.md`, `STATUS.md` | 12-04 | C5: no-send is best-supported; after send retries fail, caller still waits. D3: generated VS Code command parses; inline check passed. |
| C4 fixture-test scaffold | Luna | BLOCKED | `tests/test_gemini_parse.js`, `COORDINATION.md`, `STATUS.md` | 12-04 | Explicit no-fixture skip passes; implement DOM assertions after B4 saves the fixture. |
| D2 prompt review | Claude (review) / Luna (logged) | DONE | `COORDINATION.md`, `STATUS.md` | 12-04 | Review-only result recorded; handoff suggestions applied by Luna in D4. |
| D4 apply prompt review (handoff-local ID) | Luna | DONE | `gemini-extension/core/config.js`, `COORDINATION.md`, `STATUS.md` | 12-04 | Generic VS Code branch only; `node --check` and prompt/parser checks pass. Distinct from PLAN.md Phase D4 (feedback strings). |
| F-REDESIGN | Luna | IN PROGRESS | `gemini-extension/core/config.js`, `gemini-extension/core/main.js`, `gemini-extension/background.js`, `gemini-extension/overlay.css`, `gemini-extension/popup.html`, `gemini-extension/popup.js`, `gemini-extension/manifest.json`, `gemini-extension/icon.png`, `gemini-extension/icons/**`, `tests/**`, `docs/TESTING.md`, `README.md`, `handoff/**`, `COORDINATION.md`, `STATUS.md` | 12-04 | F0/F1 and F2.1, F2.2a/b, F2.3a, F2.4a/b/c/d/e, F2.5a complete; legacy F2.3 prompt cleanup remains blocked with no partial changes. Live bootstrap PASS: Start and authorized `list_commands` succeeded; bar showed `Active · 28 tools · VS Code`. A read-only two-step live check completed both `get_workspace_info` and `git_status`; Gemini produced an intermediate interpretation and final summary, but strict timing of that update before the second call is unverified. No project-file task or source content was submitted. Continue F3/F4 visual system, components, and branding; preserve the bridge contract. Protected files, Gemini selectors, and ports remain out of scope. |
| GEMINI-TOOLS | Luna | REVIEW | `bridge.py`, `vscode_mcp.py`, `bridge.exe`, `vscode_mcp.exe`, `requirements-build.txt`, `tests/test_bridge_health.py`, `tests/test_vscode_mcp.py`, `tests/test_gemini_parse.js`, `tests/fixtures/gemini-connector.html`, `tests/test_browser_layout.js`, `package.json`, `package-lock.json`, `docs/TESTING.md`, `COORDINATION.md`, `STATUS.md` | 12-04 | Rebuilt binaries are live; bridge status and 30-tool MCP catalog verified. Review remains useful because the DOM fixture is synthetic and no user Gemini tab was shared for live UI/DOM validation. |
| GEMINI-MODE-MIC | Luna | IN PROGRESS | `gemini-extension/providers/gemini.js`, `COORDINATION.md`, `STATUS.md` | 12-04 | User-authorized live follow-up: replace provider links with Gemini's native model picker; remove only the ambiguous send fallback after inspecting the live composer controls. |

## Queue (unclaimed)

| Task | Suggested owner | Depends on | Notes |
|---|---|---|---|
| B0 DevTools diagnosis | User | — | run `PLAN.md` §11.1 snippet, paste result |
| B3 click test | User | B1–B2 | reload extension, verify Start/dropdown/⋯ |
| C1 selector audit | OpenCode | B3 | needs live DOM or fixture |
| C6 review of C1–C3 | Claude | C1–C3 | BLOCKED: C1–C3 remain TODO; C1 awaits B3/live DOM or B4 fixture |
| F1 README/docs | Luna | E4 | after loop passes |

## Claude account rotation log

| Date | Account | Task | Session ended | Notes |
|---|---|---|---|---|
| — | — | — | — | not started |

## Handoff notes

- **D2 (Claude, 12-04):** reviewed the generic VS Code branch of `buildSystemPrompt` in `core/config.js` (lines 140-310 only; `AGENTS.md` and `PLAN.md` Â§10.5 not read). No Roblox/Luau wording leaks into the active branch. Safe to ship for testing. Apply before serious file/terminal work:
  - #2 (L190-191): one command per reply, as the last thing in the reply; never write `Output of '...'` yourself or guess a result.
  - #4 (new rule): params must be valid JSON (escape quotes and newlines); file contents only inside `content`/`new_text` strings.
  - #5 (L194): read before edit; prefer `edit_file`/`apply_patch` over `write_file`; confirm before `delete_file`, overwriting, `git_commit` (unless asked), force push, reset/checkout, risky `run_command`.
  - #6 (L195): if a tool is missing or the server is offline, retry once, then say so plainly.
  - Minor: #1 (L187, start the task if the user already gave one), #3 (L184, replace placeholder), #7 (L197, drop redundant line).
  - Open questions: how `parser.js` handles file contents containing triple backticks; whether Roblox `TOOL_NOTES` leak into VS Code commands; whether `run_command` uses a shell.
- **D2 open questions answered (Claude, 12-04, read-only, no code changed):** full detail in `handoff/claude-003-findings.md`.
  - TOOL_NOTES / `memoryNudge`: no leak into VS Code (`memoryNudge` is gated by `selectedTargetId === "roblox"` at `main.js:1877`; TOOL_NOTES keys match none of the 28 VS Code commands).
  - `run_command`: `shell=False`, but on Windows it is wrapped in `cmd.exe /c`, so metacharacters can be interpreted. No allowlist; cwd locked to workspace, 30s timeout. Policy decision needed.
  - Triple backticks in file content: no handling found in `core/`. Possible corruption of `write_file` content with nested fences. Unverified live; needs a B4-style test before treating it as a bug.
