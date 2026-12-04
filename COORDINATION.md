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
| F-REDESIGN | Luna | DONE | released | 12-04 | Committed in `3db4390`. Live bootstrap re-verified on the committed build: Start, `list_commands` (30 tools), result injection, reply read, bar `Active · 30 tools · VS Code`. The composer-cover CSS fix (`html.zs-cover-on [data-placeholder]:not([contenteditable]):not(.ql-editor)`) was proven live: editor stays `visibility:visible` while the cover is on. |
| GEMINI-TOOLS | Luna | DONE | released | 12-04 | Rebuilt binaries live (`/status` 3.9.14, `last_call`/`recent_error`, 30 tools). Live Gemini DOM validation completed 10:05 against the real page: `user-query`/`model-response`/`message-content` 1:1, `code-block` command masking, chip exclusion. The synthetic fixture remains as a fast regression net, not as the only evidence. |
| GEMINI-MODE-MIC | Luna | DONE | released | 12-04 | Committed in `3db4390`: native model picker entry, ambiguous last-control send fallback removed after inspecting live composer controls. Live send path now resolves the button by label (`Kirim pesan`). |
| C1 selector/read-path audit | OpenCode | DONE | `COORDINATION.md`, `STATUS.md` | 12-04 | Live audit on a real conversation: counts 4/4/4, 16 screen-reader nodes skipped, `.ql-editor[contenteditable='true']` and `input-area-v2` match, command JSON is fence-less inside `code-block` and still parses, tool-result turns are chip-only `user-query` nodes. Details in STATUS 10:05. |
| B4 live fixture capture | OpenCode | DONE | `tests/fixtures/gemini-live-2026-12.html`, `tests/test_gemini_parse.js` | 12-04 | Sanitized capture of a real conversation: user task, fence-less command reply with `code-block.zs-tool-hide`, chip-only result turn, composer replica. Account identity, tracking attributes, icons, and long text removed. |
| C2 send-path verification | OpenCode | DONE | `STATUS.md` (verified only, no code change) | 12-04 | Live insert lengths matched exactly (3107/3107, 762/762, 145/145), submit resolved by localized label, composer cleared on first try, no Dictation/mic activation. |
| C3 stop / wedge / reload | OpenCode | DONE | `STATUS.md` (verified only, no code change) | 12-04 | Stop fired `stopLoop`; growth-gated retries ran only while the stream grew; `stop.quiet {wedged:true}` released; composer unlocked; page reload restored the bar and did not re-run historical commands. |
| C4 fixture tests | OpenCode | DONE | `tests/test_gemini_parse.js`, `tests/test_parser.js`, `package.json` | 12-04 | Per-fixture expectations (synthetic + live) and 15 DOM-free parser cases, including triple backticks inside a string value (D2 open question). |
| F2 changelog + attribution | OpenCode | DONE | `CHANGELOG.md`, `README.md` | 12-04 | v0.1.0 changelog, GPL-3.0 attribution, known limitations, updated troubleshooting. |

## Queue (unclaimed)

| Task | Suggested owner | Depends on | Notes |
|---|---|---|---|
| B0 DevTools diagnosis | User | — | run `PLAN.md` §11.1 snippet, paste result |
| B3 click test | User | B1–B2 | DONE live 10:05 (Start/send path exercised on the committed build); keep for a fresh-profile re-check |
| C1 selector audit | OpenCode | B3 | DONE 12-04 10:05 — live DOM evidence recorded in STATUS |
| C6 review of C1–C3 | Claude | C1–C3 | C1–C3 are DONE; review can start from STATUS + fixtures |
| F1 README/docs | Luna | E4 | README/TESTING updated 12-04; keep in sync with CHANGELOG |
| F4 tag `v0.1.0` | User + OpenCode | DONE | released | 12-04 | Gate met 12-04 10:35 (§11.3 twice on fresh chats, no extension console errors, ports 18613/18614 only, snapgent 17613/17614 untouched, README/CHANGELOG written). User confirmed; annotated tag `v0.1.0` created 10:45. Local only — no remote configured. |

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
