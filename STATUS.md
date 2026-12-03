# STATUS — append-only work log

Newest entry on top. Format:
`## YYYY-MM-DD HH:MM — Agent — Task (STATUS)`

---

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
