# STATUS — append-only work log

Newest entry on top. Format:
`## YYYY-MM-DD HH:MM — Agent — Task (STATUS)`

---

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
