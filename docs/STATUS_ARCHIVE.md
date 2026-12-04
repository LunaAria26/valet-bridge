# Archived status entries

Older entries moved from STATUS.md on 2026-12-04 with user approval. Entry text is preserved verbatim.

## 2026-12-04 13:06 — Luna — Gemini web-search and Word report test (PARTIAL; WEB SEARCH FAILED)

- Live Gemini Connector test on the Word target: `get_word_status` succeeded
  and reported Word not running with zero open documents. Gemini created a new
  `Document1`, added headings and a summary, inserted a 4×3 Word table, saved
  `tmp/gemini-web-word-report-test-20261204-1255.docx`, and read it back.
- The requested web research did **not** run. Gemini emitted `google:search`,
  which the Word MCP server rejected as `unknown command "google:search"`.
  Gemini's completion explicitly says it did not use built-in web search.
  The listed ESDM/IRENA/IEA URLs are general landing pages, not verified
  source pages; no numeric findings were confirmed.
- Validation found the table's four rows and three columns, but its cells were
  empty/malformed (Word XML text was control markers such as `[` and `"`), so
  this is not a complete report. The saved document exists but should be treated
  as an incomplete test artifact. The pre-existing `Tes Gemini Connector.docx`
  was not opened in this run.
- No source code was changed. Word MCP creation, insertion, saving, and reading
  were exercised; Gemini's web-search access and usable table population failed.
  Follow-up can either leave this as a failed capability test or use independently
  verified web sources to complete the report.

## 2026-12-04 12:49 — Luna — LUNA-005 Phase 6 production promotion (PASS; LIVE TEST PENDING)

- Sensei explicitly approved promoting the tested staging executable and
  restarting only the production bridge listener. Before stopping it, verified
  PID 21376 was `bridge.exe` from this workspace, both production ports belonged
  to it, and `/status` showed version 3.9.14 with an empty queue and no busy
  calls.
- Preserved the old root binary at
  `tmp/luna005-phase6-stage-20261204/backup/bridge.pre-promotion.exe`
  (SHA-256 `94BD30C532FF3B2CD89144B9C956C616FE98592F97130DD4912E19DB7E032C81`),
  then promoted the tested staging build. The new root `bridge.exe` hash matches
  the staged SHA-256 `83BBBBB88A9EACF13DD77D6F6C98855D554D97F1518A50D5510A705574FE4093`.
- Stopped only verified PID 21376. The relaunched bridge uses a parent/child
  process pair: PID 2832 starts the workspace `bridge.exe`, and child PID 12412
  (also the same workspace `bridge.exe`) owns listeners on 18613/18614. The
  first post-launch check expected the starter PID to own the sockets; after
  inspecting the process tree, verified the actual listener executable path
  instead. No MCP child or unrelated process was stopped.
- Production verification passed: `/status` reports 3.9.14, queue 0, no busy
  calls, and one active client after the temporary check socket closed. The
  WebSocket catalog reports 46 total tools: 30 from the live `vscode` server
  and 16 from the live `word` server. Read-only `get_bridge_health` succeeded;
  no recent error was reported. `vscode_mcp.exe`, ports, and configuration were
  not modified.
- **LIVE TEST PENDING (user-only):** reload the extension, test Choose file by
  selecting a suitable test document, canceling the picker, then pressing Start.
  Do not treat the browser/Word interaction as verified until those steps pass.
- No commit made. The shell clock reads 12:49 although the preceding staged-build
  entry is stamped 12:57; that earlier append-only entry was left unchanged.

## 2026-12-04 12:57 — Luna — LUNA-005 Phase 6 staged bridge build/test (PASS; production promotion pending)

- After Sensei approved staging only, built `bridge.py` as
  `tmp/luna005-phase6-stage-20261204/dist/bridge.exe` with PyInstaller 6.22.3
  in an isolated virtual environment. No `vscode_mcp.exe` rebuild was requested
  or performed; the staged config used the existing MCP executable.
- Isolated integration test on ports 18623/18624 passed: HTTP `/status` reported
  bridge version 3.9.14; the WebSocket catalog exposed 30 tools including
  `find_references` and `get_bridge_health`; `get_bridge_health` reported
  `reachable: true`; `get_workspace_info` completed; active-client and health
  fields were present.
- The staged bridge printed the Gemini Connector banner. ASCII and UTF-16LE
  scans found zero `snapgent` occurrences. Staged SHA-256:
  `83BBBBB88A9EACF13DD77D6F6C98855D554D97F1518A50D5510A705574FE4093`.
  Root `bridge.exe` hash remained
  `94BD30C532FF3B2CD89144B9C956C616FE98592F97130DD4912E19DB7E032C81`.
- Staging processes were stopped by their verified PIDs; ports 18623/18624 are
  free. The staged build, isolated config, logs, and build environment remain
  under the ignored staging folder for review.
- **Production promotion/restart NOT AUTHORIZED** by the staging approval:
  root binaries and ports 18613/18614 remain untouched. Replacing the root
  `bridge.exe` and restarting its production PID require separate explicit
  approval. **LIVE TEST PENDING**: after authorized promotion/restart, reload
  the extension and test Choose file selection, cancellation, then Start.

## 2026-12-04 12:56 — Luna — LUNA-005 Phase 7 read-only audit (PASS; Phase 6 BLOCKED)

- Read the remaining audit targets, including the full `gemini-extension/overlay.css`,
  `popup.html`, `popup.js`, `core/guard.js`, `providers/gemini.js`,
  `background.js`, `vscode_mcp.py`, and `word_mcp.py`. No Phase 7 source edits
  were made.
- New findings for review:
  - `providers/gemini.js`: action discovery accepts `gem-icon-button`, but the
    user-send click hook queries only `button` (around lines 198–203 and 670–675).
    This may miss clicks on Gemini's custom send element; confirm with a focused
    live test before changing the selector.
  - `core/guard.js` keeps every observed scroll key in a strong `Set`; the only
    call site in `core/main.js` calls `observe()` and never `forget()`
    (`guard.js` around lines 95–116; `main.js` around line 1975). Since keys can
    be DOM elements, detached scroll targets may be retained for the tab lifetime.
    Runtime memory impact was not measured.
  - `popup.html` has a fixed “VS Code” badge (line 223), even though Word is now
    selectable. `background.js` also retains stale “DeepSeek” and “28 tools”
    comments (around lines 340 and 376).
  - The manifest loads only `providers/gemini.js` on Gemini, while `overlay.css`
    still contains host-specific rules for ChatGPT, DeepSeek, Kimi, Meta, GLM,
    Qwen, and Arena. These appear unreachable in the current manifest; retained
    pending an explicit cleanup decision.
  - The Windows `run_command` path invokes `cmd.exe /c` with no command allowlist
    (`vscode_mcp.py` around lines 611–618). Execution is rooted at the workspace
    and capped at 30 seconds; `shell=False` on `subprocess.run` does not prevent
    `cmd.exe` from interpreting the command string. This confirms the previously
    recorded policy risk; no behavior was changed.
- Final case-insensitive scans: no Antislop, `add_server`, `GITHUB_URL`,
  Sketchfab, or Discord matches. “Skills” remains only in a Kimi toolkit CSS
  comment; Roblox/Studio/Blender matches are legacy examples/comments in
  `core/main.js` and `core/config.js`, not live Roblox tool handlers. The sole
  `snapgent` source match is the protected transcript-compatibility check in
  `core/main.js` around line 5038.
- Word picker source check: cancellation returns before opening a document;
  selection must contain exactly one item, then the native dialog's chosen path
  is opened. Native Word UI testing remains pending.
- `tmp/` is already ignored by `.gitignore`; Phase 0 snapshots, backups, and
  evidence remain preserved. Recommendation: retain the named `tmp/luna005-*`
  audit artifacts through user review, then remove only those specific folders
  if they are no longer needed. No cleanup or ignore-rule change was made.
- Final verification PASS: `npm test` (static guard, 16 parser assertions, 2
  sanitized DOM fixtures, browser layout fixture, 9 Python tests); `node --check`
  for all 7 extension JS files; Python compilation for `bridge.py`,
  `vscode_mcp.py`, and `word_mcp.py`; VS Code and Word prompts exactly match
  Phase 0 snapshots (2,814 / 2,817 characters); `git diff --check`.
- **Phase 6 BLOCKED** pending explicit approval to rebuild `bridge.exe`.
  **LIVE TEST PENDING**: user must safely restart the production bridge and
  reload the extension before testing Choose file (select, cancel, then Start).
  No production bridge/binary was restarted or rebuilt. LUNA-005 file claim
  released pending that approval and the live test.

## 2026-12-04 12:55 — Luna — LUNA-005 Phase 5 Word Choose File UI (PASS)

- Added a **Choose file** button after the target selector. It is hidden for
  VS Code and visible for Word; selection updates the button and announces the
  filename. The control is token-styled, responsive, and accessible.
- The button calls `choose_document` directly through the background with a
  300-second timeout, independently of Start and the agent's `hardCap` /
  `stopWatch`. Source inspection confirms the background accepts this message
  without an agent session, adds 10 seconds to its transport timeout, and the
  bridge caps the tool timeout at 300 seconds.
- Added explicit UI handling for opened, cancelled, stale-tool, offline,
  Word-unavailable, malformed, and unconfirmed results. The selected filename
  is JSON-encoded as data in the Word system prompt; no-document and VS Code
  prompts still match the Phase 0 snapshots.
- Updated `tests/test_static_guard.js` and `docs/TESTING.md` with button/timeout/
  prompt checks and manual Word picker steps. Validation PASS: `npm test`
  (static guard, 16 parser assertions, 2 DOM fixtures, browser layout, 9 Python
  tests), all extension JS syntax checks, Python compile, prompt snapshot
  comparison, and `git diff --check`.
- **LIVE TEST PENDING**: production bridge was not restarted and Gemini was not
  reloaded. Restart the bridge manually when safe before selecting/cancelling a
  document and testing Start. Phase 6 binary rebuild remains gated on explicit
  approval; proceeding to the read-only Phase 7 audit.

## 2026-12-04 12:40 — Luna — LUNA-005 Phase 4 legacy prompt/parser cleanup (PASS)

- Removed the obsolete Roblox-only `buildSystemPrompt()` branch from
  `gemini-extension/core/config.js` using a candidate copy; verified candidate
  output against the current prompt and Phase 0 snapshots before replacing it.
  VS Code and Word prompts remain byte-for-byte identical (2,814 / 2,817 chars).
- Removed target suffix parsing (`:Edit`, `:Server`, `:Client`) from
  `gemini-extension/core/parser.js`; bare Lua markers still default to `Edit`.
  Added a focused parser test for the default and rejected suffix behavior. No
  existing Roblox-specific parser tests needed removal; the prior 15 still pass.
- Verification PASS: `npm test` (16 parser assertions, static guard, 2 DOM
  fixtures, browser layout, 9 Python tests), all extension JS syntax checks,
  Python compile, prompt snapshot comparison, and `git diff --check`.
- Search in the edited prompt/parser sources found no Roblox, Blender, Sketchfab,
  or target-suffix remnants. Next: Phase 5 Word Choose File UI.

## 2026-12-04 12:30 — Luna — LUNA-005 Phase 3 Antislop/Skills removal (PASS)

- Removed Antislop state, toggles, workspace installation, prompt rules, and UI
  from `gemini-extension/core/main.js`; removed workspace/global Skills loading,
  import, enablement, and settings UI. The Gemini model picker and MCP settings
  remain rendered and wired. Existing browser-storage values were left untouched.
- Removed `skills` and `antislopRules` prompt inputs/blocks from
  `gemini-extension/core/config.js`; the saved default VS Code and Word prompts
  match byte-for-byte (2,814 and 2,817 characters respectively).
- Removed the now-dead Skills-row selectors from `gemini-extension/overlay.css`.
  The remaining “Skills” mention in CSS refers to Gemini's own Kimi toolkit menu,
  not the removed Connector feature.
- Verification PASS: `npm test` (static guard, 15 parser cases, 2 DOM fixtures,
  browser layout, 9 Python tests), syntax check for all extension JavaScript,
  Python compile for bridge/VS Code/Word servers, and `git diff --check`.
- Next: Phase 4 prompt legacy/parser cleanup only. No live Gemini test performed.

## 2026-12-04 12:19 — Luna — LUNA-005 Phase 2 low-risk cleanup (PASS)

- `gemini-extension/core/main.js`: removed provider-era comments, the setup copy
  row/action that referenced undefined `GITHUB_URL`, and `SETUP_URL`'s now-unused
  definition. Reworded neutral comments only; runtime branches remain unchanged.
- `gemini-extension/overlay.css`: rewrote the Discord-specific layout comment.
- `gemini-extension/background.js`: removed unused `add_server` and
  `remove_server` handlers after confirming no callers; `restart_mcp` remains
  wired through popup → background → bridge.
- `bridge.py`: removed dead `studio_status`, `_last_studio`, custom-server
  mutation, and `_process_running`/`subprocess_run` code. `_process_running` had
  only the one `_studio_status` caller; no other subprocess module use remained.
- Verification PASS: all extension JS syntax checks; Python compile; `npm test`
  (static guard, 15 parser cases, 2 fixtures, browser layout, 9 Python tests).
  Per-word searches returned no `add_server`, `remove_server`, `GITHUB_URL`,
  `studio_status`, `_process_running`, Roblox, Blender, Sketchfab, or Discord in
  the targeted sources. `restart_mcp` still appears in popup, background, bridge.
- No production bridge restart. Proceeding next to Phase 3 only.

## 2026-12-04 12:17 — Luna — LUNA-005 Phase 1 evidence (PASS)

- Read and checked findings A1–A7 against source and read-only runtime evidence;
  details and file/line citations are in `tmp/luna005-evidence.md`.
- A1–A5 are confirmed; A6's suspected `snapgent` executable banner is
  unproven (no raw ASCII/UTF-8/UTF-16 string in `bridge.exe`; no runtime launch);
  A7's current count is 30 in source, executable, and production bridge, rather
  than the earlier reported 28.
- Directly read the requested `main.js` target-selection and setup-copy ranges.
  Found actual mojibake bytes on line 2076 in comments; no source behavior there.
- No production bridge restart, binary rebuild, or source-code change.

## 2026-12-04 12:16 — Luna — LUNA-005 Phase 0 preparation (PASS)

- Baseline worktree recorded before this task's edits: pre-existing modified
  `.github/copilot-instructions.md`, `README.md`, `STATUS.md`, `bridge.py`,
  extension background/core/provider/CSS files, prior handoffs, `requirements.txt`,
  and `start.bat`; untracked `handoff/LUNA_WORD_MCP_TASK.md`,
  `handoff/luna-005-independence-audit.md`, `tests/test_word_mcp_dialog.py`,
  and `word_mcp.py`. These changes were preserved.
- Baseline PASS: `npm test` (static guard, 15 parser cases, 2 fixtures, browser
  layout, 9 Python tests); `node --check` all 7 extension JS files; Python
  compile of `bridge.py`, `vscode_mcp.py`, and `word_mcp.py`.
- Saved exact baseline prompts to `tmp/luna005-baseline/{vscode,word}-prompt.txt`
  and source copies to `tmp/luna005-backup/` without overwriting existing files.
- Claimed the planned Phase 2–5 source/docs/tests and work-log files under
  `LUNA-005`. Production ports 18613/18614 remained untouched.

## 2026-12-04 11:59 — Luna — Word document picker (PASS)

- Added the `choose_document` Word MCP tool. It opens Word's native file picker,
  limits selection to `.doc`/`.docx`, opens the selected document, and returns an
  explicit `cancelled` result without opening a file if the dialog is dismissed.
- Added the tool to the read category and documented the flow in `README.md`.
  Focused tests cover selection, cancellation, schema exposure, and dispatch.
- Validation — PASS: static guard and `npm test` (9 Python tests), Python compile,
  MCP stdio (16 unique Word tools), and bridge on 18623/18624 (Word 16 + VS Code
  30 = 46 tools). Temporary bridge was stopped; test ports/log are clear.
- The native dialog was not opened during automation because it requires Sensei
  to select a real file. Production bridge was not restarted to preserve the
  active Gemini session; restart it when safe before using the new tool there.

## 2026-12-04 11:55 — Luna — Word target live UI check (PASS)

- Inspected the user's open Gemini tab in the requested account. Gemini Connector
  was visible, with **Microsoft Word** selected and status **Ready**.
- With the user's approval, clicked **Start**. The connector initialized a new
  Gemini conversation, called `list_commands` for server `word`, and received
  the 15-tool Word inventory. Gemini confirmed it was ready for instructions.
- No Word document was opened or modified. The connector remains active in the
  new conversation **Inisialisasi Koneksi Word**.

## 2026-12-04 11:50 — Luna — Word MCP verification rerun (PASS)

- Test 1 — PASS: JavaScript syntax checks, static guard (451-word prompt), and
  `npm test` (parser cases, both Gemini fixtures, browser-layout assertions, and
  6 Python tests).
- Test 2 — PASS: UTF-8 stdio `initialize` / `notifications/initialized` /
  `tools/list`; server name `word-mcp`, 15 unique tools, no protocol errors.
- Test 3 — PASS: live Word COM sequence, including actual Unicode/em-dash text,
  paragraph edit and replacement, 2x2 table, Save As, and DOCX read-back.
  Closed only the test-created document; removed the test output.
- Test 4 — PASS: temporary bridge on 18623/18624; `/status` returned v3.9.14,
  live tool catalog reported Word 15 + VS Code 30 = 45, and both startup log
  entries were present. The first harness assertion expected server data in
  `/status`; corrected verification used the bridge's `list_tools` response.
- `python -m py_compile bridge.py vscode_mcp.py word_mcp.py` passed. Temporary
  ports and test artifacts are clear; production stream port 18614 remains live.
- No integration code changed during this verification. The separate
  Choose Document brief is still unavailable in `handoff/`.

## 2026-12-04 11:25 — Luna — Word MCP integration (PASS)

- Added the Word MCP tools to visual categories and enabled target selection
  alongside VS Code. Target labels, persisted selection, enabled-server fallback,
  active-tool refresh, status display, and `list_mcp_servers` now follow the
  selected server; unknown reported servers merge without duplicate options.
- Hardened `word_mcp.py`: UTF-8 stdio, one-time COM initialization, always create
  a new Word document, and guard empty paragraph ranges. The live test exposed
  `replace_text` reporting success without applying the change; passing the COM
  `Find.Execute` arguments positionally fixed it.
- Added `PYTHONUTF8=1` to the local Word server config, a Windows-only `pywin32`
  requirement, and README setup notes for the Word target.
- Test 1 — PASS: JavaScript syntax checks, static guard (prompt stayed at 451
  words), `npm test` (parser, fixtures, browser layout, 6 Python tests).
- Test 2 — PASS: stdio `initialize`, initialized notification, UTF-8 and exactly
  15 unique tools with `serverInfo.name == "word-mcp"`.
- Test 3 — PASS: live Word COM sequence, including creating a second document,
  Unicode heading/text, paragraph edit, replace, 2x2 table, Save As, and reading
  the verified DOCX. Closed the test-started Word process and removed the test
  output.
- Test 4 — PASS: `bridge.py` on 18623/18624 logged Word (15 tools), VS Code
  (30 tools), and 45 total tools; `/status` returned 3.9.14. Stopped only the
  test bridge/process tree and confirmed production port 18614 remained live.
- Installed the bridge runtime dependencies after `aiohttp` was found missing;
  pywin32 312 was already available. Config file is local/ignored by Git.
- Next: when no session is active, restart the production bridge, reload the
  extension and Gemini tab, then select **Microsoft Word** for a manual UI check.

## 2026-12-04 10:45 — Luna — Rebrand and provenance audit (PASS)

- Updated `README.md` to use Gemini Connector branding consistently and removed a
  redundant fork statement from the introduction.
- Kept a clear GPL-3.0-or-later and SnapgentV3 upstream attribution in the License
  section. Coexistence guidance now calls it the separate Claude connector while
  retaining the important ports and Gemini site-access warning.
- Audited repository name matches: no Snapgent-named workspace files or visible
  extension UI labels found. References in the plan/status history, license and
  changelog, coexistence rules, protected reference-path rules, and legacy
  transcript compatibility are intentionally retained; removing them would
  obscure provenance or risk behavior/safety.
- No source/runtime files changed. Existing unrelated dirty edits were preserved.
- Tested: `git diff --check` PASS; no Snapgent-named workspace files; targeted
  search found only the intentional legacy transcript marker in extension code.
- Next: consider a clean-room rewrite only if the goal is an independently
  authored implementation; rebranding a derivative does not change its origin.

## 2026-12-04 10:45 — OpenCode — Tagged `v0.1.0` (release)

- Created the annotated tag **`v0.1.0`** on the release commit (user-confirmed in
  `PLAN.md` F4, which requires OpenCode + user). Message records the scope, the
  two verified live passes, and the port coexistence guarantee.
- Version consistency: `gemini-extension/manifest.json` → `"version": "0.1.0"`;
  `package.json` is the test harness only (no version field, private). `CHANGELOG.md`
  has a matching `[0.1.0] — 2026-12-04` section.
- Gate evidence is the 10:35 entry: §11.3 twice on fresh chats, no extension
  console errors, only 18613/18614 in use, snapgent 17613/17614 untouched,
  README/CHANGELOG written.
- No git remote is configured, so the tag is local only. Pushing/publishing is a
  separate decision (needs a remote and a licence/attribution review first).
- Working tree clean after the tag; no code changes in this step.

## 2026-12-04 10:35 — OpenCode — Second full pass on a fresh chat + v0.1.0 gate check (PASS)

- **Second independent pass** on a brand-new conversation (`/app` → `c833be6e5fddae6b`), after the first pass at 10:00 (`75cf8967…`):
  - Start via a real click on `#zs-action` → bootstrap prompt sent (3107 chars) → `list_commands` (30 tools) → result injected and cleared → reply read → `Active · 30 tools · VS Code`.
  - Task `list_dir tests` → `762/762` inserted, submit resolved, cleared on first try → final answer read ("9 item: 2 direktori, 7 file"). `loop.end`; 4 user / 4 model turns.
- **Stop with a real click** (not a synthetic `.click()`): `stopLoop` → `stop.drain` → growth-gated retries → `stop.quiet {wedged:true}`; bar returned to Active, cover off, editor `contenteditable=true` and accepting text. An earlier attempt did not register because the loop had already ended; hit-testing confirmed `document.elementFromPoint` at the button centre returns `#zs-stop` while it is visible, so the control itself is not covered.
- **Console check** (capture on, page reloaded, Start + bootstrap): only two errors, both Gemini's own CSP warnings (`manifest-src 'none'` for `BardChatUi/manifest.json`). No error or warning from the extension.
- **Definition-of-done check (§11.4):**
  - §11.3 twice on a fresh chat — PASS (two separate conversations).
  - No extension console errors — PASS.
  - Only 18613/18614 used — PASS (PID 12984).
  - snapgent still on its own ports — PASS (17613/17614, PID 17252, untouched).
  - README install/ports/coexistence/limits — PASS (`README.md`, `CHANGELOG.md`).
- **Cosmetic finding:** `/status.recent_error` shows `find_files: Path not found: .snapgent/skills`. That probe is the optional workspace-skills loader (one call per page load) and the failure is expected when the folder is absent; the extension already treats it as "no skills". It only makes the status field look unhealthy. Left as-is (documented), because changing `find_files` semantics for a missing path would hide real typos.
- **Tag `v0.1.0` not created:** the gate is met on our side, but `PLAN.md` F4 assigns the tag to "OpenCode + user". Ask before tagging.

## 2026-12-04 10:25 — OpenCode — Thinking-model branch checked live (PASS, no code change)

- Switched the account to Gemini's **Analisis lebih dalam (4 Neon)** mode through its own picker, ran one read-only task (`git_status`), then switched back to **Bantuan sehari-hari (4 Hydrogen)**. The picker label confirmed both transitions.
- The loop worked on the thinking model: `tool.start`/`tool.done` for `git_status`, result injected (`33/33`), reply read, `loop.end`. Bridge log: `10:20:56 <- git_status (## master)`.
- `model-thoughts` is **not** emitted by this Gemini build: 0 elements, before and after the thinking turn. Reasoning is surfaced through `<thinking-overlay>` (empty while collapsed) which sits **outside** `message-content`. Because `itemText()`/`classifyText()` read only `message-content` for assistant turns, reasoning text is structurally excluded from command parsing even without the `model-thoughts` selector. The selector is inert but harmless; no code change.
- Remaining risk, documented rather than fixed: if a future Gemini build moved reasoning *inside* `message-content`, a command drafted in reasoning would become parseable. Re-check `message-content > thinking-overlay` when the provider is next audited.
- Mode restored to the account's original setting; no model preference was left changed.

## 2026-12-04 10:20 — OpenCode — Live fixture, parser edge tests, Stop/reload verification, v0.1.0 docs (PASS)

- **B4 — live fixture captured.** `tests/fixtures/gemini-live-2026-12.html` is a sanitized capture of the real conversation from 10:05: the user task turn, the fence-less `JSON{"command":"get_workspace_info","params":{}}` reply inside `code-block.zs-tool-hide`, and the chip-only result turn. Angular `_ngcontent`/`_nghost` attributes, `jslog`, inline styles, icons, and long text nodes were removed; no account identity is present. The composer is a compact structural replica (`input-area-v2` + `.ql-editor` + send button).
- **C4 — tests against both fixtures.** `tests/test_gemini_parse.js` now carries per-fixture expectations instead of one hard-coded shape, and asserts on the live capture: `user-query`/`model-response` counts, screen-reader label exclusion, `parseToolCalls` returning `get_workspace_info`, `classifyText(..., ".zs-chip")` starting at `Output of '…'` while `itemText` still sees the chip label, `code-block.zs-tool-hide` masking, and the real editor/anchor selectors.
- **New DOM-free parser suite.** `tests/test_parser.js` (15 cases) covers fence-less JSON, fenced envelopes, triple backticks inside a string value, raw newlines/tabs inside strings, braces inside strings, legacy `{tool, arguments}`, `###MCP_TOOL###`, safe vs. unsafe salvage, DSML, open-block detection, and injected-feedback detection. This closes the D2 open question: nested fences inside `write_file` content parse correctly. `npm test` now runs it.
- **C2 — send path re-verified live.** Insert lengths matched exactly on every send (`3107/3107`, `762/762`, `145/145`), the submit control resolved by the localized label, the composer cleared on the first try, and Dictation/mic was never activated.
- **C3 — Stop and reload verified live.** `#zs-stop` fired `stopLoop`; the self-heal retried only while the stream kept growing, then released with `stop.quiet {wedged:true}`. Afterwards the bar returned to `Active · 30 tools · VS Code`, the cover was off, and the editor accepted text again. A page reload restored the bar (`Ready.`), left the composer unlocked, and the sweep re-chipped historical turns with `resultAfter:true` without re-executing any tool.
- **Docs for v0.1.0.** Added `CHANGELOG.md` (0.1.0 entry, fixes, verified behaviour, limitations), updated `README.md` (30 tools, live status, known limitations, GPL-3.0 attribution, troubleshooting row for the cover-CSS bug), and `docs/TESTING.md` (new tests, both fixtures, fixture-capture procedure, live pass note).
- **Encoding.** `STATUS.md` was valid UTF-8 but four double-encoded sequences (`â€"` for `—`, `Â·` for `·`) were repaired; no other document has mojibake.
- **Validation.** `npm test` PASS: static guard, 15 parser cases, 2 fixture sets, headless layout (`hitInsideBar:true`, `domMovesIn1s:0`), 6 Python tests. Bridge `/status` still 3.9.14, `active_clients:1`, `recent_error:null`.
- **Not done / open.** Thinking turns (`model-thoughts`) still unexercised live (no thinking model produced one). C6 review and the `v0.1.0` tag remain open; a second full checklist pass on a fresh profile is the gate for the tag.

## 2026-12-04 10:05 — OpenCode — Live validation of committed build + C1 read-path audit (PASS)

- Build under test: commit `3db4390`, unpacked `gemini-extension` loaded in Chrome (Profile 9). Live header reports `2410631060058@student.unsika.ac.id`; UI is Indonesian (`Minta Gemini`, `Kirim pesan`).
- Bootstrap on the committed build: Start sent the prompt, Gemini emitted `list_commands`, the connector ran it (`tools.cached {n:30}`), injected the result (`send.inserted {len:3107,want:3107}`, `send.click {found:true, via:"button{Kirim pesan}"}`, `send.cleared {tries:1}`), read the reply, and settled at bar `Active · 30 tools · VS Code`. No `start.noToolCall`.
- Composer-cover fix verified live (the earlier root cause): with `html.zs-cover-on` applied, `.ql-editor` computes `visibility: visible` and the placeholder `::after` computes `hidden`; no `#zs-hotfix-test` style tag exists. The old failure chain (hidden editor → focus refused → `insertText` false) can no longer occur.
- Real task round trip: typed "Jalankan tool get_workspace_info…" → `tool.runCat {category:"read"}`, `tool.start`, `tool.done {ok:true}`, chip `done`, result injected (`send.inserted {len:145,want:145}`), `loop.end`, `response {kind:"text"}`, final summary read back. Conversation ended with 4 `user-query` / 4 `model-response`.
- C1 read-path live evidence:
  - `user-query` 4, `model-response` 4, `message-content` 4 — one reply node per response, so `querySelector(S.reply)` is unambiguous.
  - 16 `.cdk-visually-hidden` / screen-reader nodes present in the transcript, confirming `textWithout()` must skip them.
  - `model-thoughts` 0 in this conversation — the thinking branch is still unverified live (no thinking turn was produced).
  - `input-area-v2` 1; `.ql-editor[contenteditable='true']` matches; the send control only exists while the composer has text.
  - Gemini renders commands fence-less as `JSON{"command":…,"params":…}` inside `code-block`; `parseToolCalls` still recognized both calls. `message-content.zs-cmd-mask` plus `display:none` hides the raw JSON from the user.
  - Tool-result turns are `user-query` nodes whose only visible child is `.zs-chip`; the injected text sits under `.zs-hidden > *:not(.zs-chip){display:none}`. Every user-turn read passes `.zs-chip` as `excludeSel`, so chip labels never contaminate anchored matching.
- Regression suite on the committed tree: `npm test` PASS (static guard, fixture parse, headless layout, 6 Python tests). `/status` reports 3.9.14 with `last_call {list_dir, ok:true}` and `recent_error: null`.
- Coordination: released `F-REDESIGN`, `GEMINI-MODE-MIC`, `GEMINI-TOOLS`; recorded C1 as DONE. Remaining known gaps: thinking-model path untested live, C4 fixture still synthetic, and older STATUS headers still carry mixed-encoding mojibake.

## 2026-12-04 04:23 — Luna — GEMINI-TOOLS build and runtime verification (PASS; live Gemini DOM pending)

- Runtime deployment completed after the user selected **rebuild and restart**:
  - Installed build/runtime dependencies in a temporary virtual environment from `requirements-build.txt`; PyInstaller 6.22.3.
  - Built both executables in staging and smoke-tested the staged MCP executable (30 tools, `find_references`, and explicit stale-health-schema error handling).
  - Tested staged `bridge.exe` + `vscode_mcp.exe` together on isolated test ports. The health tool returned a valid status summary.
  - Stopped only the verified prior bridge/MCP process tree, replaced both root executables with the hash-verified staged builds, and restarted through `start.bat` on the unchanged ports 18613/18614.
- Live verification after restart:
  - `/status` on 18614 reports version `3.9.14`, `active_clients: 1`, empty queue, and the added `last_call`/`recent_error` fields.
  - The installed `vscode_mcp.exe` advertises 30 tools; direct `get_bridge_health` returned `reachable: true` and one active client; `find_references` returned the expected source location.
  - `npm test` PASS: static guard, sanitized provider fixture, headless Chrome layout (`hitInsideBar: true`, `domMovesIn1s: 0` under 34 composer mutations), and 6 Python tests. Python compile and JavaScript syntax checks PASS. `npm audit --omit=optional`: 0 vulnerabilities.
- Temporary build, test-port processes, and rollback copies were cleaned after successful verification. `requirements-build.txt` and `package-lock.json` preserve reproducible dependencies; `docs/TESTING.md` notes that source tests do not rebuild executables.
- Remaining limitation: the Gemini fixture is synthetic/sanitized, not a captured live page. The browser relay currently has no shared tabs, so no live Gemini DOM or bar UI was inspected after restart. No prompt or project contents were sent through Gemini.
- Optional `.snapgent/skills` case needs no code change: `loadWorkspaceSkills()` already returns on missing/failed/empty `find_files` results without logging an error.
- Next: review the small source/runtime diff; if desired, provide a saved sanitized Gemini DOM or share the Gemini tab for live selector/UI verification.

## 2026-12-04 04:15 — Luna — Gemini tooling suggestions (PARTIAL; source tests PASS)

- Implemented in Python source:
  - `bridge.py`: `/status` now includes active WebSocket-client count, latest tool duration/result, and a bounded summary of the latest tool error.
  - `vscode_mcp.py`: added read-only `get_bridge_health` and bounded `find_references` with literal, case-sensitive/insensitive, whole-word or substring matching and file/line/column results. Health remains available when no VS Code workspace is detected. No port or Gemini selector changed.
- Fixture/test work:
  - Added a sanitized **synthetic contract fixture**, not a captured Gemini account DOM; parser/provider checks now exercise turn selection, screen-reader text exclusion, reply/thinking separation, composer selection, bar anchor, and tool-block masking.
  - Added a headless Chrome layout check for fixed `#zs-root`, `hitInsideBar`, and `domMovesIn1s` while the fixture composer is mutated. It does not execute the extension content-script placement loop; a live Gemini check is still required.
  - The optional `.snapgent/skills` loader already returns without logging when `find_files` is unavailable/failed/empty; no code change was needed.
- Validation: `npm test` PASS (static guard, provider fixture, headless browser, 6 Python tests); Python compile PASS; Pylance reports no new diagnostics in changed code. `npm audit --omit=optional`: 0 vulnerabilities.
- Runtime blocker: `start.bat` launches `bridge.exe` and `config.json` launches `vscode_mcp.exe`, both last modified 2026-11-26. The active `127.0.0.1:18614/status` endpoint returns only `version, seq, queue, busy, subscribers`; it does not include the new health fields. The selected Python environment has no PyInstaller, `websockets`, or `aiohttp`. Therefore the current running connector still uses the old 28-tool binaries; the new tools are not live yet.
- User selected **rebuild and restart**. The build will be staged and tested before replacing either executable; restart is limited to the bridge PID listening on 18613.

## 2026-12-04 03:57 — Luna — Gemini progress narration live test (PARTIAL)

- With user approval, submitted a read-only two-step test in the requested Gemini tab: `get_workspace_info` then `git_status`. Both tool calls completed.
- `get_workspace_info` confirmed workspace `OpenCode Brainstorming`, path `<workspace>`, and `is_git_repository: true`. `git_status` reported branch `master`, 11 modified files, 1 deleted file, and 3 untracked items.
- Gemini produced a plan, an intermediate statement interpreting the workspace result and naming Git status as the next check, and a final summary. The accessible transcript did not establish that the intermediate statement appeared before the second tool call, so the strict timing requirement remains unverified.
- No file contents were read, no shell command was run, and this live check made no project-file changes.

## 2026-12-04 03:41 — Gemini — Remove legacy icon.png and finalize F-REDESIGN docs (PASS)

- Deleted `gemini-extension/icon.png` after confirming `manifest.json` only references `icons/icon-{16,48,128}.png` and no runtime code references `icon.png`.
- Updated `README.md` status banner to reflect verified `v0.1.0` redesigned UI and live VS Code MCP operations (`Active · 28 tools`).
- Validation: `node tests/test_static_guard.js` PASS.


## 2026-12-04 03:23 — Luna — Narrow popup fix and Gemini MCP capability audit (PASS; bounded skips)

- Fixed the popup at very narrow widths: below 240px, actions switch to one column and use reduced horizontal padding. Added a static regression assertion in `tests/test_static_guard.js`.
- Verified at 152px in Chrome: the four action buttons are stacked, each fits within the 132px content width, and the document has no horizontal overflow (`scrollWidth` equals the 152px viewport). Screenshot confirms the labels remain visible.
- Latest live inspection of the requested Gemini tab shows the redesigned `Gemini Connector` bar/menu and two brand marks. Start completed successfully; Gemini returned the VS Code command catalogue with 28 tools and the connector reached `Active · 28 tools`.
- Live command checks passed: `run_command` returned Node `v26.13.1` and Git `2.55.0.windows.5`; `get_workspace_info`, `get_project_info`, and read-only `git_status` returned workspace details and branch `master`.
- In the user-approved isolated `__gemini_connector_probe__` folder, create/read/search/list/info/edit/patch/write/copy/move/delete-file operations succeeded. `get_file_outline` returned 0 items for the small Markdown probe. The first `apply_patch` request omitted required `edits`, returned an error, and succeeded after correction. `delete_file` correctly refused directories; Gemini then removed the now-empty approved probe folder with `rmdir`. Verified the folder is absent.
- Runner limitation, not a connector failure: `run_project_script` reports no root `package.json`; `run_tests` reports no supported test setup. `get_project_info` likewise found no project manifests.
- Scope limits: `git_diff`, `git_log`, `git_branches`, `git_add`, and `git_commit` were not verified; staging/commit were deliberately not attempted. Gemini's final prose claimed some uncalled Git tools had passed, so only observed tool-result chips are counted here. Its attempt to use unsupported `delete_dir` failed; cleanup remained confined to the approved probe path.
- Final validation: `node --check tests/test_static_guard.js` and `node tests/test_static_guard.js` PASS. The older 02:58 live note is superseded: the current requested tab is on the redesigned build and its bootstrap completed. No real project file contents were read for the probe. Local preview server was stopped; its tab was already closed.

## 2026-12-04 02:58 — Luna — Gemini live source check (BLOCKED; active session preserved)

- User confirmed the entry's “Loaded from” folder is `<workspace>\gemini-extension` and that the visible Stop state is expected.
- After one user-authorized page reload, the same tab still showed the old yellow bar and no `.zs-brand-mark`; a Stop control was visible. The extension source currently in this workspace is therefore not reflected in the observed page.
- No Stop/control button was clicked, no model was selected, no prompt was sent, and no workspace content was read. I left the expected active session undisturbed.
- LIVE TEST remains pending. Resume only after the active session is safely finished and the user confirms the current page can be reloaded again; then check whether the new logo, blue token styling, menu, and popup appear before exercising send behavior.

## 2026-12-04 02:57 — Luna — Gemini live reload verification (BLOCKED)

- User confirmed the extension and Gemini tab were reloaded. Read-only inspection of the requested tab still shows the old build: no `.zs-brand-mark`, the old `Gemini` bar control, and the previous yellow styling. This does not appear to be the redesigned files currently in this workspace.
- No button was clicked, no model was selected, no prompt was sent, and no workspace content was read. The live UI/send-path validation is still pending.
- Next: verify in `chrome://extensions` that the enabled unpacked Gemini Connector points to `<workspace>\gemini-extension`, click its Reload control, then refresh the Gemini tab. Do not select a model or submit a task during that reload check.

## 2026-12-04 02:55 — Luna — F-REDESIGN F3–F7 implementation checkpoint (CODE PASS; LIVE TEST PENDING)

- Changed:
  - `gemini-extension/overlay.css` (tokens at lines 4–100; token-based Gemini component layer at 1543–1938; preserves `#zs-root` z-index and pointer-event contract).
  - `gemini-extension/core/main.js` (connector mark at 2553; accessible chip controls at 2700–2747; redesigned bar/menu at 3434–3919; setup/banner/image close labels).
  - `gemini-extension/core/config.js` (active parse-error and reminder branding; legacy Roblox prompt branch intentionally untouched).
  - `gemini-extension/popup.html` (full popup layout and synchronized light/dark tokens); `popup.js` (preserves icons while updating action labels).
  - `gemini-extension/icons/logo.svg`, `mark.svg`, and `icon-{16,32,48,128}.png`; `manifest.json` points to the new 16/48/128 icons. Old `icon.png` is retained as a user-decision cleanup candidate.
  - `tests/test_static_guard.js` and `tests/ui-preview.html`; updated `README.md` and `docs/TESTING.md`.
- Tested:
  - `node --check` on all 7 extension JS files and both test scripts: PASS.
  - `node tests/test_static_guard.js`: PASS (manifest/assets/ports/hooks, accessible button markup, token synchronization, selected text/status contrast pairs, active VS Code prompt and parser example).
  - `node tests/test_gemini_parse.js`: expected SKIP; no `tests/fixtures/gemini-*.html` fixture exists.
  - `python -m py_compile bridge.py vscode_mcp.py`: PASS; bytecode was written to and removed from a unique temp directory.
  - Browser preview in attached Chrome: popup at 340px in light/dark mode and the static component page at 340px show no horizontal overflow; buttons have accessible labels/titles. The local preview server and tabs are closed.
  - Read-only inspection of the requested Gemini tab still showed the previously loaded UI (`Active · 28 tools · VS Code`, old `snapgentV3` menu); no click, model change, prompt, or workspace content access was made. User-reported workspace reading remains unverified in this pass.
- LIVE TEST PENDING: reload Gemini Connector in `chrome://extensions`, then reload the Gemini tab. Verify the new branding/menu/popup, Gemini-native model picker, send-vs-Dictation behavior, console, and one explicitly approved harmless end-to-end task.
- Blockers / limitations: this workspace is not a Git repository, so phase commits and `git diff --check` are unavailable. Historical CSS declarations before the new token component layer still contain legacy hardcoded colors; the static guard verifies the new active component layer, not a full legacy stylesheet migration. Legacy provider/parser/prompt references remain in documented protected files; the active VS Code prompt and Gemini menu are checked separately. Do not retry the previously twice-failed coordination-row edit.
- Next: user reload/live review; then record results and resolve the retained `icon.png` candidate.

## 2026-12-04 02:40 — Luna — Gemini bootstrap smoke test (PASS; F3/F4 unblocked)

- Live check in the requested Gemini tab showed `Ready.` and target `VS Code`. After approval, Start completed: the connector sent its bootstrap prompt, read Gemini's reply, ran the single authorized `list_commands` call, sent its result back, and read the follow-up. Final bar: `Active · 28 tools · VS Code`; the transcript had two model responses and the connector chip showed `list_commands · result`.
- This verifies the startup send/read/catalog round trip, bridge/workspace readiness, Start, and active tool count. It does not verify a user task that reads project files. No source contents were read or sent to Gemini, no file was changed, and no model was changed.
- F2.3 legacy prompt cleanup remains blocked as previously recorded. The handoff's live gate for proceeding to F3/F4 is now passed; continue with visual redesign and local/visual validation.

## 2026-12-04 02:35 — Luna — Frontend redesign prep and live gate (IN PROGRESS)

- Inspected `E:\Work\Koding\Makenai Web 2`: it is a static artist portfolio. Use only its visual direction—pale canvas, glacier-blue accents, dark ink, fine borders, generous spacing, responsive layout, visible focus, and reduced-motion support. Do not copy its artwork or branding.
- Live inspection of the requested Gemini tab shows the extension bar as `Ready.` with target `VS Code`. The Gemini-native model picker was previously verified; no prompt was sent and no model was changed in this pass.
- Branding is still unfinished: the in-page menu/onboarding say `snapgentV3`, and the extension icon is the previous white bracket mark.
- F2 live send/read gate remains pending. Before F3/F4, request approval for one harmless smoke prompt that explicitly forbids workspace tool use; stop before any tool call or file access. No workspace contents will be sent as part of this test.
- No source files changed in this preparation pass. Next: clear the approved live gate, then implement the blue visual system, refresh the popup/in-page components and logo, and run focused checks.

## 2026-12-04 02:27 — Luna — Gemini model menu live check (PASS; branding deferred)

- Live check in the requested Gemini account: the extension now shows the “Gemini model” section, and its “Choose model” button opens Gemini’s native picker with the account’s available choices. No model was changed and no prompt was sent.
- Confirmed the visible menu brand is still `snapgentV3`. Defer the user-visible rename to “Gemini Connector” to the planned branding phase after the F2 live gate; do not rename internal command/protocol identifiers as part of that UI change.
- Provider send-path behavior remains LIVE TEST PENDING; no prompt was submitted to exercise it.

## 2026-12-04 02:23 — Luna — Gemini model/mic follow-up (PARTIAL)

- Changed: `gemini-extension/core/main.js` removes the external AI-provider grid and adds a button to open Gemini's native model picker; the model choices stay account-specific. `gemini-extension/providers/gemini.js` no longer guesses the last active composer control, since the microphone is in the same control area. `gemini-extension/overlay.css` drops the obsolete provider grid styles. Added a supplemental claim in `COORDINATION.md`.
- Live inspection: the requested Chrome profile opened Gemini successfully. Its current picker showed Otomatis, Bantuan sehari-hari (4 Hydrogen), and Analisis lebih dalam (4 Neon). The composer exposed the microphone as “Dikte” and the send control as “Kirim pesan”, which the existing send-label matcher recognizes. No model was selected and no prompt was sent; the temporary composer text was cleared.
- Tested: `node --check` for `core/main.js` and `providers/gemini.js` PASS; `node tests/test_gemini_parse.js` exits 0 with expected SKIP because no `tests/fixtures/gemini-*.html` fixture exists; CSS brace balance PASS; search confirms no `AI_SITES`, “Switch AI”, `.zs-site-grid`, or `lastResortSend` references remain in the changed implementation files. The live model-picker label matcher also matched the observed Gemini button.
- User report: workspace reading works; not independently retested in this follow-up.
- LIVE TEST PENDING: page reload retained the old provider menu, so the extension itself still needs reloading before the new menu or send-path change can be verified live. After reloading it, confirm the model button opens Gemini’s native picker and that sending never targets “Dikte”. Do not submit a prompt or switch models without a separate test prompt/approval.
- Blocker / Next: extension-management reload was not completed in this pass. Keep F3/F4 gated until the updated extension has been reloaded and checked. No commit was created because this session reports the workspace is not a Git repository.

## 2026-12-04 02:20 — Luna — F-REDESIGN F2 checkpoint (PARTIAL)

- Final checks: `node --check` all 7 required JavaScript files PASS; parser test exits 0 with expected no-fixture SKIP; CSS brace counts match; `git diff --check` PASS.
- Active VS Code prompt remains unchanged at 358 words / 2,213 characters, SHA-256 `d34d3964ce6f9b27125847b962e1846b38a7911cea38258a8ba88dc14bee01cb`.
- F2 is not complete: the large legacy `buildSystemPrompt` block remains blocked after repeated patch-context failures. Remaining guarded/parser-specific legacy code is retained rather than risking loop/provider behavior.
- LIVE TEST PENDING: user must reload the extension in Gemini and verify send/read, bridge offline, workspace readiness, Start, and active tool count. Do not start F3/F4 before this check.
- Blocker: the F-REDESIGN row in `COORDINATION.md` is stale after its update failed twice; the failure is recorded in the F2.4f entry and the edit was not retried.

## 2026-12-04 02:19 — Luna — F-REDESIGN F2.3c TOOL_NOTES removal (PASS)

- Removed the Roblox-only `TOOL_NOTES` registry and its list_commands annotation lookup. Prior D2 audit confirmed none of its keys overlap the 28 VS Code commands; the active VS Code prompt and command schema output remain unchanged.
- Validation: `node --check` for `core/config.js` and `core/main.js` PASS; parser test exits 0 with expected no-fixture SKIP; `git diff --check` PASS; search confirms no `TOOL_NOTES` references remain in `gemini-extension/`.
- LIVE TEST PENDING: reload the extension in Gemini and verify bridge offline, workspace readiness, Start, and active tool count before F3.
- Next: continue safe F2 cleanup. The blocked large legacy prompt substep and twice-failed coordination-row update remain documented; do not retry either here.

## 2026-12-04 02:18 — Luna — F-REDESIGN F2.3b unused feedback cleanup (PASS)

- Removed the unused `studioOffline` feedback and `memoryNudge` helper/export after confirming no callers remain. The active generic VS Code prompt and tool-category mapping are untouched.
- Validation: `node --check gemini-extension/core/config.js` and `core/main.js` PASS; parser test exits 0 with expected no-fixture SKIP; `git diff --check` PASS; search confirms no `studioOffline`/`memoryNudge` references remain in `gemini-extension/`.
- LIVE TEST PENDING: reload the extension in Gemini and verify bridge offline, workspace readiness, Start, and active tool count before F3.
- Next: continue safe F2 cleanup. The blocked large legacy prompt substep and stale coordination-row note remain documented; do not retry either here.

## 2026-12-04 02:17 — Luna — F-REDESIGN F2.4h generic blocked-tool feedback (PASS)

- Replaced Roblox-specific suggestions in blocked-tool errors with generic text-oriented/available-command guidance and removed the unsupported `execute_luau` chip-body special case. Provider-specific image handling remains unchanged.
- Validation: `node --check gemini-extension/core/main.js` PASS; parser test exits 0 with expected no-fixture SKIP; `git diff --check` PASS; targeted search confirms the removed user-facing Roblox command suggestions are gone.
- LIVE TEST PENDING: reload the extension in Gemini and verify bridge offline, workspace readiness, Start, and active tool count before F3.
- Next: continue safe F2 cleanup. The coordination row is intentionally not being retried after the prior twice-failed context update; F2.3 prompt cleanup remains blocked.

## 2026-12-04 02:16 — Luna — F-REDESIGN F2.4g unsupported Luau tool handling (PASS)

- Removed Roblox-only `datamodel_type` defaults, player-input defaults, the 20-second `execute_luau` timeout, Luau-specific error rewriting, and code-specific chip argument summaries. The generic tool timeout and error handling remain; the VS Code tool set does not include those commands.
- Validation: `node --check gemini-extension/core/main.js` PASS; parser test exits 0 with expected no-fixture SKIP; `git diff --check` PASS; search confirms these execution-only branches are gone.
- LIVE TEST PENDING: reload the extension in Gemini and verify bridge offline, workspace readiness, Start, and active tool count before F3.
- Next: continue safe F2 cleanup. The coordination row remains stale because its update failed twice; this is recorded in the preceding STATUS entry. Prompt cleanup remains blocked after repeated patch-context failures.

## 2026-12-04 02:15 — Luna — F-REDESIGN F2.4f dead Roblox response paths (PASS)

- Removed the unreachable Roblox-only Studio-offline response handling and memory-nudge insertion from tool feedback. Generic tool result/error behavior and the selected-server tools reminder remain.
- Validation: `node --check gemini-extension/core/main.js` PASS; parser test exits 0 with expected no-fixture SKIP; `git diff --check` PASS; search confirms no `selectedTargetId === "roblox"` or `memoryNudge` references remain in `main.js`.
- LIVE TEST PENDING: reload the extension in Gemini and verify bridge offline, workspace readiness, Start, and active tool count before F3.
- Next: continue independent F2 cleanup groups. The F2.3 legacy prompt cleanup remains blocked after repeated patch-context failures.
- Blocker: updating the F-REDESIGN row in `COORDINATION.md` failed twice on patch-context matching; it still lists F2.4e/F2.5a as latest. Per the plan, stopped retrying this documentation edit.

## 2026-12-04 02:14 — Luna — F-REDESIGN F2.5a legacy MCP CSS cleanup (PASS)

- Removed the unused custom-server list, health, field, remove-button, and spinner CSS (dark and light themes). Kept the active MCP settings popup styles; a workspace search found no runtime markup using the removed selectors.
- Validation: overlay CSS brace counts match; `git diff --check` PASS; search finds no removed selector names in `gemini-extension/`.
- LIVE TEST PENDING: reload the extension in Gemini and verify bridge offline, workspace readiness, Start, and active tool count before F3.
- Next: continue independent F2 cleanup groups. The F2.3 legacy prompt cleanup remains blocked after repeated patch-context failures.

## 2026-12-04 02:13 — Luna — F-REDESIGN F2.4e degraded-start cleanup (PASS)

- Removed the now-unreachable degraded-start action branch/style and unused Roblox SVG icon. Generalized the stale bar-label comment.
- Validation: `node --check gemini-extension/core/main.js` PASS; parser test exits 0 with expected no-fixture SKIP; overlay CSS brace counts match; search confirms no `start-degraded`, unused Roblox icon, or "Start Roblox agent" references.
- LIVE TEST PENDING: reload the extension in Gemini and verify bridge offline, workspace readiness, Start, and active tool count before F3.
- Next: continue independent F2 cleanup groups. The F2.3 legacy prompt cleanup remains blocked after repeated patch-context failures.

## 2026-12-04 02:12 — Luna — F-REDESIGN F2.2b / F2.4d (PASS)

- Removed the remaining Roblox-only health guard from the VS Code command-list path. With the last `s.studio` consumer gone, removed background Studio telemetry state, heartbeat polling, and status payload fields; bridge ping/reconnect and per-server status payloads remain unchanged.
- Validation: `node --check gemini-extension/core/main.js` and `background.js` PASS; `node tests/test_gemini_parse.js` exits 0 with expected no-fixture SKIP; `git diff --check` PASS; search confirms no `studio_status`, `studioApp`, `studioProc`, or `s.studio` references remain in `gemini-extension/`.
- LIVE TEST PENDING: reload the extension in Gemini and verify bridge offline, workspace readiness, Start, and active tool count before F3.
- Next: continue independent F2 cleanup groups. The F2.3 legacy prompt cleanup remains blocked after repeated patch-context failures.

## 2026-12-04 02:11 — Luna — F-REDESIGN F2.4c VS Code status paths (PASS)

- Removed the unreachable Roblox-specific active/fresh-chat status branches and simplified `setStatus` to use the VS Code server only. Removed the now-unused Studio/place/addon status flags; workspace readiness checks and bridge alerts remain.
- Kept Studio telemetry transport because a separate guarded Roblox health path in `core/main.js` still reads `s.studio`; remove that only after its remaining consumer is cleaned up.
- Validation: `node --check gemini-extension/core/main.js` PASS; `node tests/test_gemini_parse.js` exits 0 with expected no-fixture SKIP; `git diff --check` PASS; search confirms removed status flags and status branches have no remaining references.
- LIVE TEST PENDING: reload the extension in Gemini and verify bridge offline, workspace readiness, Start, and active tool count before F3.
- Next: continue independent F2 cleanup groups. The F2.3 legacy prompt cleanup remains blocked after repeated patch-context failures.

## 2026-12-04 02:10 — Luna — F-REDESIGN F2.3a VS Code tool categories (PASS)

- Replaced the Roblox-specific tool-category lookup with the F1 mapping for all 28 VS Code tools (`read`, `search`, `edit`, `run`, `git`); protocol `list_commands` remains `read`, and unknown tools remain `tool`.
- Validation: `node --check gemini-extension/core/config.js` PASS; inline VM assertions for all 28 tools and both fallbacks PASS; `node tests/test_gemini_parse.js` exits 0 with expected no-fixture SKIP.
- Blocker: repeated attempts to remove the large legacy prompt block with `apply_patch` failed to match; no partial changes were applied by those attempts. Per plan, stopped this substep rather than retrying the same edit.
- Next: continue independent F2 cleanup groups; revisit the blocked prompt/API cleanup only after its patching blocker is resolved. Live browser validation remains pending.
- LIVE TEST PENDING: browser DOM/send path remains user-only.

## 2026-12-04 01:55 — Luna — F-REDESIGN F2.2a background comment cleanup (PASS)

- Removed the obsolete bridge timing table (including old port/Roblox-offline measurements) and generalized the `list_tools` timeout rationale. No runtime logic, connection/retry behavior, or message fields changed.
- `popup.js` has no matching Roblox/Studio/addon references, so it remains unchanged.
- Deferred `studio_status` telemetry removal: `core/main.js` still consumes `studio`, `studioApp`, and `studioProc` when a stored Roblox target is selected. Removing those fields now would break that existing path before F2.4 migrates the target UI/state.
- Validation: `node --check gemini-extension/background.js` PASS; parser test exits 0 with expected no-fixture SKIP; removed-comment search has no matches.
- Next: finish safe F2.2 cleanup without disconnecting the current status contract; continue only after verifying each dependent call site.

## 2026-12-04 01:48 — Luna — F-REDESIGN F2.4b single VS Code target (PASS)

- Normalized saved target state to `vscode`, limited the target selector and MCP settings options to VS Code, and removed the custom-server display-name cache. The bridge's full `servers` status payload remains intact; the agent loop and tool-routing protocol were not changed.
- Validation: `node --check` for `core/main.js` and `core/config.js` PASS; parser test exits 0 with expected no-fixture SKIP; search confirms the removed custom-server cache has no remaining references.
- F2.3 prompt/feedback/notes cleanup remains blocked after repeated patch-context failures. Live browser test remains pending.

## 2026-12-04 01:45 — Luna — F-REDESIGN F2.1 manifest cleanup (PASS)

- Removed Firefox-only `browser_specific_settings` and the obsolete MV3 `background.scripts` entry; retained `background.service_worker`, content scripts, CSP, and host permissions.
- Kept both local host permission patterns because `background.js` explicitly tries WebSocket URLs for both `127.0.0.1:18613` and `localhost:18613`. No port or CSP change.
- Validation: JSON parse and manifest invariants PASS; removed-key search has no matches; `node tests/test_gemini_parse.js` exits 0 with the expected no-fixture SKIP. Browser load/live test remains pending.
- Next: F2.2 background/popup-only cleanup; preserve bridge connection/retry and message behavior.

## 2026-12-04 01:41 — Luna — F-REDESIGN F2.4a comment cleanup (PASS)

- Updated the `main.js` bridge description to VS Code and corrected the image-tool comment to match the new generic category lookup. No runtime logic changed.
- Reordered the F1/F2 entries into descending timestamp order; the earlier F0 entry remains below them as expected.
- Validation: `node --check gemini-extension/core/main.js` and `core/config.js` PASS; parser test exits 0 with expected no-fixture SKIP; stale-comment search PASS.
- F2.3 legacy prompt/feedback/notes cleanup remains blocked after two patch-context failures; no source changes from those failed attempts.
- LIVE TEST PENDING: extension send/read behavior still needs browser validation after F2.

## 2026-12-04 01:35 — Luna — F-REDESIGN Fase 1 inventory (PASS)

- Added `handoff/luna-004-inventory.md`: per-file target-reference classification, UI/DOM/CSS map, all popup IDs, and a 28-tool VS Code category mapping.
- Confirmed no whole project file is a safe unused-file candidate; `icon.png`, bridge executables, and the parser test are referenced. A legacy CSS block is only a candidate, not confirmed for removal.
- F1 was read-only for source code. No code tests rerun for this documentation-only phase; F0 baseline remains recorded as passing. Gemini live DOM/send validation is still pending.
- Removed the two ignored bytecode artifacts generated by F0 `py_compile` (`__pycache__/bridge.cpython-312.pyc`, `__pycache__/vscode_mcp.cpython-312.pyc`); they were transient, not project files.

## 2026-12-04 01:20 — Luna — F-REDESIGN Fase 0 (PASS)

- Baseline snapshot: `3a083ea` (`[baseline] snapshot before frontend redesign`); excluded `config.json` and `logs/`.
- Tested: `node --check` all 7 required JS files PASS; `python -m py_compile bridge.py vscode_mcp.py` PASS; `node tests/test_gemini_parse.js` SKIP as expected (B4 fixture absent, exit 0).
- LIVE TEST PENDING: Gemini extension send path and DOM interactions remain user-only.
- Next: Fase 1 inventory. No redesign files changed yet.

## 2026-12-04 00:55 — Luna — D4 apply D2 prompt suggestions (DONE)

- Applied the requested wording to the generic VS Code prompt only. `node --check` passes; generated prompt is 358 words (+112), its fenced JSON example parses, and parser preserves triple-backticks inside a `write_file` content string. Roblox `TOOL_NOTES` do not currently overlap VS Code tool names; Windows `run_command` invokes `cmd.exe /c` (shell), while POSIX uses direct argv. The handoff's D4 ID is distinct from PLAN.md Phase D4.

## 2026-12-04 00:49 — Luna — D2 prompt review (DONE); C6 blocked

- D2 review: generated VS Code prompt is concise (246 words), has no active Roblox/Luau wording, and its command format matches the parser. Recommend replacing “the exact files they named” with “the user's workspace and requested scope; do not touch unrelated files.” Review task complete; prompt is not ship-as-is until that ambiguity is resolved. C6 cannot start because C1–C3 are still TODO (C1 awaits B3/B4).

## 2026-12-04 00:43 — Luna — C4 fixture-test scaffold (BLOCKED)

- Added `tests/test_gemini_parse.js`; `node --check` passes and the test reports SKIP because B4 has not saved a Gemini DOM fixture. DOM assertions remain pending that fixture.

## 2026-12-04 00:36 — Luna — C5 read-path + D3 prompt/parser audit (DONE)

- C5: strongest evidence is failed send/no Gemini turn; send retry exhaustion still reaches `waitForResponse`. D3: actual VS Code bootstrap JSON matches the parser (inline Node check PASS). C4 remains blocked on B4 and the absent DOM fixture.

## 2026-12-04 00:15 — OpenCode — Send-path fix: DOM drift in Gemini's composer controls

Live diag sequence (user, one Start click) proved the prompt was never sent:

```
send            {"text":"context: Gemini Connector is ...","busy":false}
send.retype     {}                                   ← 7.3 s later, editor still empty
send.click      {"found":false,"pending":false}      ← send control never found
send.cleared    {"tries":1}                          ← 20 ms later: empty ⇒ "sent" (false positive)
empty.why       {"branch":"preStart","rep":0}
start.noToolCall{"kind":"empty",...}
```

Tag census of the same live page: `GEM-ICON-BUTTON:21`, `GEM-ICON:5`,
`BUTTON:16`, `RICH-TEXTAREA:1`, `INPUT-AREA-V2:1`, `AUTO-SUGGEST:1`,
`MAT-PROGRESS-SPINNER:1`, and **no `USER-QUERY` / `MODEL-RESPONSE`** (nothing was
ever sent). So the 2026-06 selectors / icon assumptions are stale for Chrome 158:

**Fixes applied — `gemini-extension/providers/gemini.js`**
1. `actionButtons()` now queries `button, gem-icon-button` (was `button` only).
2. `iconName()` reads `mat-icon, gem-icon` (was `mat-icon` only).
3. New `ariaLabel()` + `findButtonByLabel()`: send/stop also matched by
   full-match localised label (`send|kirim|envoyer|enviar…`), so a renamed icon
   no longer breaks the send.
4. `lastResortSend()`: with text present, the last enabled non-stop control is
   the submit button (guarded on non-empty text).
5. `setEditorText()` forces `contenteditable="true"` before injecting — a
   non-editable host made `execCommand("insertText")` a silent no-op.
6. New `pasteText()` fallback: if the editor is still empty after `execCommand`,
   dispatch a `ClipboardEvent("paste")` with `text/plain` (same mechanism
   `attachImages` already uses for files).
7. **No more false-positive send**: `typeAndSend` returns `false` when the
   composer is still empty, so `submitAndGetBase` retries and then shows
   "Message could not be sent" instead of hanging 60 s.
8. New self-documenting diags: `send.forceEditable`, `send.pasteFallback`,
   `send.inserted {len,want}`, `send.noButton {ctrls:[…]}`, and `send.click`
   now reports `via` (the exact control + label + icon it clicked).

Syntax checks pass. **Not yet validated live** — needs reload + one Start click.

**Next:** user reloads the extension and the Gemini tab, clicks Start, and reports
`send.inserted` / `send.click.via` / whether a `<user-query>` appears.

---

## 2026-12-03 23:50 — OpenCode — `start.noToolCall` narrowed to `kind:"empty"`

Live console evidence (user, Gemini tab):

```
[zs-diag] empty.why { branch:"preStart", rep:0, th:0, rp:0, gen:false, run:false }
[zs-diag] start.noToolCall { kind:"empty", textLen:0, media:0, ... }
```

Snippet result in the same tab at the same moment:

| Probe | Value | Meaning |
|---|---|---|
| `userQueries` (`user-query`) | **0** | no user turn exists in the DOM |
| `modelResponses` (`model-response`) | **0** | no assistant turn exists |
| `messageContent` | **0** | — |
| `.conversation-container` | **0** | — |
| `editorLen` (`.ql-editor`) | **0** | composer empty (post-send state) |

Conclusions:
- This is **NOT** a prompt/format problem. `kind:"empty"` + `branch:"preStart"`
  means the read path never saw a new assistant turn within 60 s.
- All three structural selectors (`user-query`, `model-response`,
  `.conversation-container`) returning 0 simultaneously is bigger than "one
  selector drifted". Either (a) the prompt was never actually submitted and the
  chat is genuinely empty, or (b) Gemini's turn elements were renamed in the
  current build (Chrome ~158, Dec 2026) and the provider matches nothing.
- `providers/gemini.js` is byte-identical to snapgent's original except the
  `barMount()` → `barAnchor()` swap (verified by diff), and its DOM notes say
  "validated live, 2026-06" — 6 months stale, so (b) is plausible.
- `send.click` path does not verify that a user turn appeared; it only checks
  that the `arrow_upward` button exists, so a miss is silent.
- Bridge/MCP are healthy throughout (`tools.fetched {n:28}`); the `stall.detected`
  and `[Violation]` lines are perf breadcrumbs, not errors.

Blocked on one discriminator: a tag census of the live page (which element names
the conversation actually uses). Browse MCP relay is still `paired-offline`, so
the user must paste one snippet (or open the browse profile / a CDP-enabled
Chrome so I can read the DOM myself).

---

## 2026-12-03 23:24 — OpenCode — Bridge smoke test (PASS) + target cleanup

- **Bridge verified live** on our dedicated ports with `ZS_BRIDGE_PORT=18613`:
  `server listening on 127.0.0.1:18613`, progress channel on `18614`,
  `[vscode] MCP server up (28 tools advertised)`, `ready 28 tools available`.
  `/status` returned `{"version":"3.9.14", ...}`. Instance stopped afterwards.
- Confirmed snapgent's own bridge stays on **17613** (untouched).
- Note: the copied `bridge.exe` defaults to 17613 when no env is set; `start.bat`
  exports `ZS_BRIDGE_PORT=18613` / `ZS_BRIDGE_STREAM_PORT=18614`, so normal use is
  correct. Rebooting the exe from source is a later polish item (F3) if we want
  the compiled default and "Gemini Connector" log branding.
- Target UI reduced to **VS Code only**: removed the Roblox/EffectCraft entries
  from the dropdown and the MCP settings list; `selectedTargetId` now defaults to
  `"vscode"` on a fresh install; tool-server fallback switched from `"roblox"` to
  `"vscode"`. Roblox-only code remains as dead legacy branches, not user-facing.
- Rebranded the unstable-pill comment and `#zs-dot` tooltip to Gemini Connector.

**Next:** user reloads the unpacked extension, runs `start.bat`, opens a fresh
Gemini chat, and runs the `docs/TESTING.md` §2 diagnostic + click test.

---

## 2026-12-03 — OpenCode — Bootstrap + bar fix (CODE DONE, LIVE TEST PENDING)

- Created Gemini Connector skeleton in this workspace from snapgentV3.
- Extension is now Gemini-only (`manifest.json`: one content script, GEMINI
  hosts only, CSP port 18613).
- `background.js`: `PORT = 18613`, `PROVIDER_URLS = ["https://gemini.google.com/*"]`.
- Bridge default port changed to 18613; `start.bat` sets 18613/18614 and frees
  only 18613. `config.json` points at local `vscode_mcp.exe` with
  `VSCODE_WORKSPACE` pinned to this folder.
- **Bar fix:** removed `barMount()` from `providers/gemini.js`, added
  `barAnchor()` so the core uses anchored mode (bar stays in `#zs-root`, outside
  Angular's composer subtree). `#zs-root` raised to `z-index: 2147483647` and
  given `pointer-events: none` with children `auto` (`overlay.css`).
- **Prompt:** generic VS Code MCP prompt tightened and rebranded; removed Roblox
  wording from the generic branch and from `bridgeOffline` / `staleExtension`.
- Syntax checks pass for all JS + Python.
- Not yet tested in a browser.

**Next:** user reloads the unpacked extension, starts `start.bat`, opens Gemini on
a **fresh chat**, and runs the `PLAN.md` §11.1 diagnostic + click test.
