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
| REBRAND-AUDIT | Luna | DONE | released | 12-04 | README uses Gemini Connector branding, keeps concise Claude-connector coexistence instructions, and retains explicit GPL/upstream attribution. No old-name files or visible UI labels identified; historical and compatibility references remain intentionally. |
| WORD-MCP | Luna | DONE | `word_mcp.py`, `config.json`, `requirements.txt`, `README.md`, `gemini-extension/core/config.js`, `gemini-extension/core/main.js`, `COORDINATION.md`, `STATUS.md` | 12-04 | Word MCP integration and required tests pass. Changes are in the working tree; production bridge on 18613 was not restarted. |
| WORD-MCP-RETEST | Luna | DONE | `COORDINATION.md`, `STATUS.md` | 12-04 | Re-ran Tests 1–4 from `handoff/LUNA_WORD_MCP_TASK.md`; all passed. Temporary bridge used only 18623/18624 and was stopped cleanly. |
| WORD-MCP-LIVE-UI | Luna | DONE | `COORDINATION.md`, `STATUS.md` | 12-04 | Live check in the requested Gemini account passed: Microsoft Word selected; startup `list_commands` returned 15 Word tools. No document was modified. |
| WORD-CHOOSE-DOCUMENT | Luna | DONE | `word_mcp.py`, `gemini-extension/core/config.js`, `README.md`, `tests/test_word_mcp_dialog.py`, `COORDINATION.md`, `STATUS.md` | 12-04 | Native Word file picker implemented; selection/cancel tests, 16-tool MCP stdio, full npm test, and isolated bridge integration passed. Production bridge left running to protect the active Gemini session. |
| LUNA-005 | Luna | BLOCKED | released | 12-04 | Phases 0–5, read-only Phase 7, staged Phase 6, and authorized production promotion/restart complete. Live Choose file test remains pending with the user. See STATUS.md. |
| LUNA-005-PHASE6-STAGE | Luna | DONE | released | 12-04 | Staged bridge build and 30-tool integration passed on 18623/18624; staged hash and root-binary unchanged check recorded in STATUS.md. Production binaries/ports untouched. |
| LUNA-005-PHASE6-PROMOTION | Luna | DONE | released | 12-04 | Promoted staged SHA-256 `83BBBBB88A9EACF13DD77D6F6C98855D554D97F1518A50D5510A705574FE4093` after preserving the original binary backup. Restarted only verified PID 21376; production catalog/health checks passed (30 VS Code + 16 Word tools). Live Choose file test remains pending. |
| GEMINI-WEB-WORD-TEST | Luna | DONE | released | 12-04 | Live test recorded in STATUS.md: Word MCP document creation/save/read worked; search command unavailable on Word target and inserted table data malformed. No source changes. |
| WORD-START-REQUIRES-DOCUMENT | Luna | DONE | released | 12-04 | Start is gated in the UI and session bootstrap until a Word document is selected; static regression guard and manual checklist added. `node --check gemini-extension/core/main.js` and `npm test` pass. Live UI check remains pending. |
| LUNA-006 | Luna | BLOCKED | released | 12-04 | Source work and scoped commit `57d8ff2` complete. GATE-A build/restart was not approved; production allowlist is not active until that gate. GATE-B defaults retained; Word/browser live checks remain user-only. |
| LUNA-007 | Luna | BLOCKED | released | 12-04 | F1/F2/F3 pass; F4 `apply_report_template` remains a known issue and is deferred per LUNA-007-DIAG. Test document is mixed-state; no further Word writes. See STATUS 15:58. |
| LUNA-007-DIAG | Claude (atas permintaan user, Luna mentok) | DONE (apply_report_template DITUNDA, known issue) | `word_mcp.py`, `tests/test_word_mcp_formatting.py`, `STATUS.md`, `COORDINATION.md` | 12-04 | Diagnosis error COM `-2147467259` di `apply_report_template`. Tambah nama properti di pesan error + tes COM palsu. Tidak menyentuh bridge.py, prompt, atau produksi. Uji live Word dijalankan user. |
| LUNA-008 | Luna | DONE | released | 12-04 | G0–G6 complete. Promoted and verified R3 build on 18613/18614; user-reported Choose file + Start showed `active 26 tools Tes003.docx`, connection accepted. Commit `38545a070bfe4a769e670060718b498628b8c143` contains only `bridge.py` and `tests/test_bridge_health.py`. |
| VALET-PLAN | Claude | DONE | released | 12-04 | Rapikan brief VALET-001 (nama final Valet Bridge, catatan git status kotor) dan tulis brief tes Luna VALET-002. Hanya dokumen; tanpa source, build, atau git. |
| VALET-001 | DeepSeek | DONE | feature/valet | 12-04 | F1-F4 committed (6f013cf..488f512); F1/F2 runtime confirmed by DeepSeek on staging ports after clearing orphan PID 2464 (Luna blocker); F4 manual-tray gate still pending Luna/user; continuing F5. Commits `[V1]`–`[V4]` are present; F5-F7 now committed (through 2501538); F7 live test PASS (V7d be2cd29 fixed popup layout). F0-F7 done by DeepSeek; F8 build script handed to Claude by user decision (stop at F8 gate before production promotion). Claim released. |
| VALET-002 | Luna | BLOCKED / RELEASED | released | 12-04 | Automated checks for `[V1]`–`[V4]` pass. F1/F2 runtime checks were blocked by orphan PID 2464; DeepSeek then cleared it (own orphan) and confirmed F1/F2 runtime on staging ports 18623/18624. F4 visual tray check remains LIVE TEST PENDING. |
| VALET-001-F9 | DeepSeek | DONE | feature/valet | 12-04 | Rename 'Gemini Connector' -> 'Valet Bridge' via APP_NAME + consistent strings (config, main, parser, providers, overlay, popup, manifest, bridge.py, start.bat, README, TESTING, static guard, ui-preview). zs- prefix / extension ID / ports / legacy session-note detector preserved at that time. Historical docs and fixture filename untouched. npm test + py_compile green. LIVE TEST PASS (user). Tray/binary still F8 build until rebuilt. |
| VALET-001-F8 | DeepSeek | SUPERSEDED / RELEASED | released | 12-04 | Earlier production bundle/PID 12440 record superseded by the user-authorized LUNA-VALET-F8-REBUILD deployment. |
| VALET-001-F8-ORIG | DeepSeek | DONE | feature/valet | 12-04 | F8 build script DONE by DeepSeek (build.py). PyInstaller onedir --noconsole into tmp/f8-build/dist/valet; sidecar vscode_mcp.exe gap fixed. SHA-256 valet.exe E5439EF0...9CC172; legacy-brand scan PASS. Staging 18623/18624 PASS (status 200, 56 tools, origin gate ok). GATE F8 held: no production promotion without user approval. Files: build.py, STATUS.md, COORDINATION.md. |
| LUNA-VALET-F8-REBUILD | Luna | DONE | released | 12-04 | Rebuilt, deployed, and launched requested bundle as PID 11024. SHA-256 `1A1EE4CCDB8A218DAE723D25A198AF0C11E33DF9564B72474637F8E6E565C09B`; `/status`, origin gate, and 56-tool catalog passed. Tray/Gemini visual check remains LIVE TEST PENDING. |
| LUNA-AUDIT-2026-12-05 | Luna | DONE | released | 12-05 | Sequential execution of LUNA_PLAN Phases 1–3; final verification recorded in STATUS.md. |
| REPO-CLEANUP | Luna | BLOCKED | `COORDINATION.md`, `STATUS.md`, `__pycache__/`, `tests/__pycache__/`, `tmp/f8-build/`, `tmp/f8-stage/`, `tmp/css1.txt`, `tmp/css2.txt`, `tmp/f8-build.log`, `tmp/m1.txt`, `tmp/m2.txt`, `tmp/m3.txt`, `tmp/main_3870_3960.txt`, `tmp/repr.txt`, `tmp/repr2.txt`, `tmp/sg.txt`, `tmp/valet_f0_bridge.out`, `tmp/valet_verify_stream_origin.py` | 12-05 | Four scratch files removed. Remaining cleanup blocked when sandbox policy revoked access to `tmp`; enable workspace `tmp` write/delete access to continue. Backups, production `dist/`, dependencies, logs, and historical Markdown preserved. |
| GITHUB-READY | Luna | PASS (SOURCE + PACKAGE) | released | 12-05 | Public repo `LunaAria26/valet-bridge` is live on `main`; Windows test and ZIP build passed in Actions runs `47412954040` and `47413316404`. Package artifact uploaded. No release/tag created or pushed. |
| PUBLIC-DISTRIBUTION | Luna | PUBLISHED / VERIFIED | released | 12-05 | Public source and Windows ZIP artifact are available at `https://github.com/LunaAria26/valet-bridge`; workflow test/build passed. First versioned GitHub Release remains intentionally unpublished. |
| PUBLIC-HISTORY-GATE | Luna | DONE | released | 12-05 | Rewrote all 18 local refs (172 reachable commits; 51 path occurrences replaced across 26 blobs); scan of 969 reachable objects reports zero remaining path matches. Pre-scrub refs are backed up in ignored `tmp/valet-before-history-scrub.bundle`; no old refs are configured for push. |
| GITHUB-PUBLICATION | Luna | DONE | released | 12-05 | Created public repository, pushed scrubbed current history to `main`, configured and verified `origin/main` at 0/0, and confirmed Windows CI tests plus ZIP build pass. No version tag or release created. |
| DOCS-CLEANUP-NO-UPSTREAM-BRAND | Luna | WORKTREE DONE / HISTORY BLOCKED | `README.md`, `CHANGELOG.md`, `AGENTS.md`, `PLAN.md`, `COORDINATION.md`, `STATUS.md`, `build.py`, `valet-extension/core/main.js`, `CLAUDE.md`, `LUNA_PLAN.md` | 12-05 | Removed completed internal Markdown and all non-legal mentions from the current tree; the legacy marker was removed. Official GPL text and applicable notices remain. Current-tree search is clean. Public historical commits still contain old references; repo rules reserve rewriting/force-push for the human or OpenCode, so Luna will not rewrite them. |
| RELEASE-v0.1.1 | Luna | PUBLISHED; CORRECTION REQUESTED | `COORDINATION.md`, `STATUS.md` | 12-05 | User published `v0.1.1` manually with the ZIP and checksum. User confirmed the intended app/release version is `0.1.0` (manifest). See RELEASE-VERSION-CORRECTION. |
| RELEASE-VERSION-CORRECTION | Luna | BLOCKED — OWNER ACTION REQUIRED | `COORDINATION.md`, `STATUS.md` | 12-05 | User approved withdrawing public `v0.1.1` and replacing it with `v0.1.0` at app commit `b39f03c`. Repo rules reserve destructive remote tag deletion for the human or OpenCode; Luna must not delete the published release/tag. Provided owner-run GitHub CLI commands; do not touch the unrelated `node_modules/.package-lock.json`. |

## Queue (unclaimed)

| Task | Suggested owner | Depends on | Notes |
|---|---|---|---|
| B0 DevTools diagnosis | User | — | run `PLAN.md` §11.1 snippet, paste result |
| B3 click test | User | B1–B2 | DONE live 10:05 (Start/send path exercised on the committed build); keep for a fresh-profile re-check |
| C1 selector audit | OpenCode | B3 | DONE 12-04 10:05 — live DOM evidence recorded in STATUS |
| C6 review of C1–C3 | Claude | C1–C3 | C1–C3 are DONE; review can start from STATUS + fixtures |
| F1 README/docs | Luna | E4 | README/TESTING updated 12-04; keep in sync with CHANGELOG |
| F4 tag `v0.1.0` | User + OpenCode | DONE | released | 12-04 | Gate met 12-04 10:35 (§11.3 twice on fresh chats, no extension console errors, ports 18613/18614 only, other bridge ports untouched, README/CHANGELOG written). User confirmed; annotated tag `v0.1.0` created 10:45. Local only — no remote configured. |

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
