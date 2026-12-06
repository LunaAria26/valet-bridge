# Testing — Valet Bridge

Two layers: automated syntax checks (any agent) and manual browser tests (user).

## 1. Automated tests

Install the JavaScript test dependency once with `npm install`. The browser
checks use headless Google Chrome (`channel: "chrome"`); Chrome must be installed.
Run the complete suite with `npm test`.

These tests exercise the source. They do not replace the executable files in
the workspace or the existing `dist/` folder. `python build.py` creates a
self-contained Windows ZIP under `tmp/valet-package-build/`; its isolated build
directory is separate from previous production and staging outputs.

```powershell
node --check tests/test_gemini_parse.js
node --check tests/test_parser.js
node --check tests/test_browser_layout.js
node --check valet-extension/background.js
node --check valet-extension/core/main.js
node --check valet-extension/core/parser.js
node --check valet-extension/core/config.js
node --check valet-extension/providers/gemini.js
node --check valet-extension/popup.js
node tests/test_parser.js
node tests/test_workspace_gate.js
node tests/test_persona_anchor.js
node tests/test_persona_custom.js
node tests/test_gemini_parse.js
node tests/test_static_guard.js
python -m py_compile bridge.py vscode_mcp.py word_mcp.py
python -m unittest discover -s tests -p "test_*.py"
python build.py
```

The full test suite runs in the Windows GitHub Actions workflow. A restricted
local sandbox may block the loopback sockets used by the Python tests; do not
skip those tests to work around that environment limit.

The provider test runs against every `tests/fixtures/gemini-*.html` file, with
per-fixture expectations:

- `gemini-connector.html` — synthetic contract fixture (stable, hand-built).
- `gemini-live-2026-12.html` — sanitized capture of a real Gemini conversation
  (2026-12-04): one user task, the fence-less JSON command reply, and the
  chip-only tool-result turn. Angular tracking attributes and icons were removed
  and long text nodes truncated, but tags, classes, and nesting are real. It
  covers the shapes the synthetic fixture cannot: `user-query` markup, the
  screen-reader label, `message-content.zs-cmd-mask`, `code-block.zs-tool-hide`,
  and the `.zs-chip` that sits inside a result turn.

`tests/test_parser.js` is DOM-free and covers the command formats seen live:
fence-less JSON, ```` ```json ```` envelopes, triple backticks *inside* a string
value, raw newlines/tabs inside strings, braces inside strings, the legacy
`{tool, arguments}` schema, `###MCP_TOOL###` envelopes, safe vs. unsafe salvage
of cut-off commands, DSML detection, and injected-feedback detection.

The headless layout test checks `#zs-root`, `hitInsideBar`, and `domMovesIn1s`
while the fixture composer is mutated. It does not execute the extension's
content-script placement loop. Keep the live Gemini checklist below for that.


The Python tests cover whole-word symbol references, bridge health response
validation, extension-origin allowlist behavior, UTF-8/newline-safe file edits,
workspace discovery from VS Code storage (including local/remote workspaces),
and workspace tool availability without an active workspace. Word file-policy
tests cover supported extensions and explicit overwrite behavior using COM
mocks.

## 2. DevTools diagnostic (before/after the bar fix)

Open `https://gemini.google.com/app`, press F12 → Console, paste:

```js
(async () => {
  const bar = document.querySelector('#zs-bar');
  const btn = document.querySelector('#zs-action');
  if (!bar || !btn) return 'bar/start not found';
  const r = btn.getBoundingClientRect();
  const hit = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
  const chain = [];
  for (let n = hit; n && chain.length < 6; n = n.parentElement)
    chain.push(n.tagName + (n.id ? '#' + n.id : '') +
      (typeof n.className === 'string' && n.className
        ? '.' + n.className.split(/\s+/).slice(0, 3).join('.') : ''));
  let moves = 0;
  const mo = new MutationObserver(() => moves++);
  mo.observe(bar.parentElement, { childList: true });
  await new Promise((res) => setTimeout(res, 1000));
  mo.disconnect();
  return {
    state: document.querySelector('#zs-state')?.innerText,
    startDisabled: btn.disabled,
    hitElement: chain,
    hitInsideBar: !!(hit && hit.closest('#zs-bar')),
    barParent: bar.parentElement?.tagName + '.' + (bar.parentElement?.className || ''),
    barPointerEvents: getComputedStyle(bar).pointerEvents,
    parentPointerEvents: getComputedStyle(bar.parentElement).pointerEvents,
    fieldsetDisabled: bar.closest('fieldset')?.disabled ?? null,
    insideInert: !!bar.closest('[inert]'),
    domMovesIn1s: moves
  };
})()
```

After the anchored fix we expect:
- `barParent` = `DIV` with `id="zs-root"` (not the composer's `<fieldset>`)
- `hitInsideBar` = `true`
- `insideInert` = `false`
- `domMovesIn1s` = 0 (the bar is no longer re-inserted every frame)

### 2.1 Capturing a new live fixture

Only capture from a conversation you are allowed to keep. In the Gemini tab,
after running one task through the connector:

```js
const KEEP = /^(class|contenteditable|data-placeholder|aria-label|type|disabled)$/;
const clean = (el, max = 100) => {
  const c = el.cloneNode(true);
  const walk = (n) => {
    if (n.nodeType === 1) {
      for (const a of [...n.attributes]) if (!KEEP.test(a.name)) n.removeAttribute(a.name);
      if (/^(SCRIPT|STYLE|SVG|IMG|SOURCE|VIDEO|AUDIO|MAT-ICON|GEM-ICON)$/.test(n.tagName)) { n.remove(); return; }
      for (const ch of [...n.childNodes]) walk(ch);
    } else if (n.nodeType === 3 && n.nodeValue.length > max) {
      n.nodeValue = n.nodeValue.slice(0, max) + "…";
    }
  };
  walk(c);
  return c.outerHTML;
};
const uq = [...document.querySelectorAll("user-query")];
const mr = [...document.querySelectorAll("model-response")];
const html = '<div class="conversation-container">\n' +
  clean(uq[uq.length - 2]) + "\n" + clean(mr[mr.length - 1]) + "\n</div>";
copy(html); // then paste into tests/fixtures/gemini-<date>.html
```

Add the page wrapper (`<!doctype html><html><body>…`) and a comment describing
what was captured. Keep a composer replica if the fixture needs `barAnchor()`.

Practical rules:
- Keep `user-query`, `model-response`, `message-content`, `code-block`, and the
  composer (`input-area-v2` + `.ql-editor`). Drop `_ngcontent-*`/`_nghost-*`
  attributes, `jslog`, inline styles, `<svg>`, `<img>`, and tracking ids.
- Truncate long text nodes (~100 chars) so the fixture stays small; the tests
  only need the shape and the command envelope.
- Never include account identity, email addresses, or private file contents.
- Register expectations for the new file in `tests/test_gemini_parse.js`; the
  suite fails on unknown fixtures only if you add one without a spec.

## 3. Manual browser checklist

The changed UI is not live until the unpacked extension is reloaded. Use the
Gemini tab/account intended for this connector; do not change models or submit
a task that can read or edit files unless that task is explicitly intended.

Live pass recorded 2026-12-04 on the committed build: reload → Ready, Start →
bootstrap + `list_commands` (30 tools) → `get_workspace_info` round trip → Stop
mid-generation → composer usable → page reload leaves the composer unlocked and
does not re-run historical commands.

### Reload and popup
- [ ] Open `chrome://extensions` and press **Reload** on Valet Bridge.
- [ ] Reload the Gemini tab; confirm exactly one connector bar appears.
- [ ] Confirm the toolbar icon is the new blue connector mark.
- [ ] Open the extension popup: product name/version, connection state, tool
  count, server list, and Reconnect / Restart / Resume / Settings are visible.
- [ ] With the bridge offline, the popup says to run `start.bat`; with it online,
  it shows connected state and bridge version.
- [ ] At a 340px-wide popup, no horizontal scrollbar or clipped controls appear.

### In-page bar and menu
- [ ] The bar sits above the Gemini composer and the composer remains usable.
- [ ] The bar's target control offers the enabled **VS Code** and **Microsoft
  Word** MCP targets; no other AI/provider choices are listed.
- [ ] **Choose file** is hidden for VS Code and visible for Microsoft Word.
- [ ] With Microsoft Word selected and no file chosen in the current page, the
  status asks to choose a Word document and **Start** is disabled. Clicking
  Start must not begin a session.
- [ ] Choose a safe test document before **Start**; confirm the selected filename
  appears on the button, then Start and confirm a harmless read-only Word status
  check refers to the selected document.
- [ ] While the agent is active, open the picker again; confirm the button is
  disabled while the dialog is open and updates after a document is selected.
- [ ] Cancel after a document is already open; confirm a clear cancellation
  message and that the active document did not change.
- [ ] If the bridge is offline, the Word tool is missing, or Word cannot start,
  confirm the UI reports the error and does not claim a document was selected.
- [ ] The model control opens Gemini's native picker and shows the choices
  available to the signed-in account; do not select a model for this check.
- [ ] Open the menu and verify Connection, Behavior, About, VS Code tool count,
  extension version, and bridge version.
- [ ] Check focus-visible outlines with keyboard navigation and readable states
  in both light and dark browser themes.
- [ ] At narrow viewport widths, the bar and menu fit without horizontal
  overflow; long labels are clipped with a useful title.
- [ ] When they occur naturally, Ready, Starting, Active, Error, Stopping,
  bridge-offline, and MCP-not-ready states include text as well as color.

### Prompt language, file commands, and VS Code workspace
- [ ] In a fresh chat, ask a harmless question in Indonesian; confirm the whole
  reply stays in Indonesian. Repeat in English in another fresh chat and
  confirm the whole reply stays in English.
- [ ] With a local folder open in VS Code, confirm the extension can obtain its
  active workspace through `get_workspace_info` and **Start** remains available.
- [ ] In a safe test workspace, request creation and then a small edit of a
  disposable file. Confirm each operation uses a Valet Bridge command and the
  tool result confirms the write; do not use Gemini Canvas or its built-in
  editor as a substitute.
- [ ] If the model replies to a file-change request with code but no command,
  confirm Valet Bridge sends a correction nudge and the file remains unchanged
  until a valid file command succeeds.
- [ ] Only in a disposable test profile/workspace, verify a confirmed
  no-folder or unsupported remote status is explained and disables **Start**;
  after opening a local folder, confirm the workspace probe recovers and
  **Start** becomes available. Do not close an active work folder just to run
  this negative test.

The Word picker requires the running bridge to have the `choose_document` tool.
Restart the bridge manually when safe before testing it; the connector must not
restart the production bridge automatically.

### Word report formatting tools
- [ ] After updating `word_mcp.py`, restart only the Word MCP server from the
  extension popup when no Word task is active; confirm its catalogue includes
  26 Word tools.
- [ ] Save As accepts `.doc`, `.docx`, and `.pdf`; verify the resulting file
  format in Word. Existing files are refused unless `overwrite: true` is
  explicitly provided.

### Bridge extension-origin allowlist
- [ ] Verify the unpacked extension ID in `chrome://extensions` and configure
  `ZS_BRIDGE_ALLOWED_EXTENSION_IDS` in `start.bat` before rebuilding the bridge.
- [ ] After the approved staged rebuild/restart, confirm the listed extension
  connects and an unlisted Chrome extension origin is rejected. Requests
  without an Origin header remain allowed for native clients and tests.
- [ ] Choose a safe test document before Start, then apply `academic_en` (A4)
  or `business`; confirm a repeated application leaves page setup and styles
  unchanged.
- [ ] Apply `academic_id` without `margins_cm`; verify the document's existing
  margins remain unchanged while the report styles are applied. Ask about
  margins after the document is created, then use `set_page_setup` if needed.
- [ ] Use one `append_blocks` request for a heading, paragraph, bullet, and
  populated table. Confirm the whole input is rejected before writing if a
  later block is malformed.
- [ ] Call `get_document_format` and verify the actual section margins, paper,
  orientation, and Normal/Heading/C caption/table/bibliography styles in Word.
- [ ] Check the document visually in Microsoft Word, including proofing
  language, page numbers, and table cell contents. COM-mock tests do not replace
  this live verification.

### Tool chips and send path
- [ ] A harmless approved tool call shows its name, short arguments, state icon,
  and expandable monospace output; verify a failed call is visibly distinct.
- [ ] For a harmless multi-step read-only task, confirm a concise plan appears
  before the first command, each result is briefly interpreted before the next
  command, and the final report distinguishes completed, failed, and skipped
  steps without dumping raw logs.
- [ ] For a run/test command, confirm its purpose is stated before execution and
  its observed result is reported afterward; no status claim should precede the
  result.
- [ ] Confirm the connector submits through Gemini's Send control and never
  activates the microphone/Dictation control.
- [ ] Confirm Stop halts the loop, and page reload leaves the composer usable.
- [ ] Once per release, switch Gemini to a thinking mode, run one read-only tool
  task, and confirm the loop still completes and no reasoning text is executed;
  switch back afterwards.
- [ ] Check the console for new errors and verify there is no duplicate bar.

### Persona anchor and SSE reconnect (live test pending)
- [ ] In a new Gemini chat, start Valet Bridge and run a harmless `read_file_lines`
  request large enough to return at least 24,000 characters. Ask a follow-up in
  Indonesian; verify the reply keeps the Sensei/saya persona and Indonesian
  language, and the tool result chip still shows only its normal summary/stats.
- [ ] Toggle Persona off and run another harmless tool call; verify the next
  reply is neutral and contains no Sensei/saya persona.
- [ ] Use only a staging bridge on ports 18623/18624 for the live-view check.
  Open `/events`, reconnect the browser client, and verify already-seen event
  IDs are not replayed as duplicate table rows.

### Persona kustom
- [ ] Save a custom persona of fewer than 1,200 characters, open a new chat, and
  verify the custom style replaces the default Persona voice.
- [ ] Confirm the persona editor is English: `Custom persona (optional)`,
  placeholder starting with `Example:`, `Save`, `Clear`, `Persona saved.`, and
  `Unsaved changes.`; no Indonesian label remains in that card.
- [ ] Clear the custom persona and start a new chat; verify the default voice
  returns. Turn Persona Off with custom text saved and verify the reply is
  neutral.
- [ ] Save text containing a system-note line, separator, marker, code fence,
  and `Output of '...'`; verify sanitization removes them and the hard language
  and Valet file-command rules remain in effect.

Do not deliberately disconnect a bridge or induce a tool error if the workspace
is in active use. The full project-file task remains separate from the
startup/catalogue smoke test recorded in `STATUS.md`.

## 4. Where to look when it fails

| Stage | Evidence |
|---|---|
| Bridge down | `logs/bridge_debug.log`, popup status |
| Bar not clickable | §2 diagnostic |
| Send failed | `[zs-diag]` console entries, `send.*` events |
| Gemini ignored the command | the assistant turn text; check prompts |
| Parser failed | console `[zs-diag]` parse events |
| MCP tool failed | bridge log `[call]` / `<-` lines |
