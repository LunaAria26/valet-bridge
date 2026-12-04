# Testing — Gemini Connector

Two layers: automated syntax checks (any agent) and manual browser tests (user).

## 1. Automated tests

Install the JavaScript test dependency once with `npm install`. The browser
checks use headless Google Chrome (`channel: "chrome"`); Chrome must be installed.
Run the complete suite with `npm test`.

These tests exercise the Python source. They do not rebuild the bundled
`bridge.exe` or `vscode_mcp.exe`; the current `start.bat` and `config.json` use
those executables by default.
For Windows package builds, install `requirements-build.txt` in an isolated
virtual environment, build into a staging directory, and smoke-test both
executables before replacing the workspace binaries.

```powershell
node --check tests/test_gemini_parse.js
node --check tests/test_browser_layout.js
node --check gemini-extension/background.js
node --check gemini-extension/core/main.js
node --check gemini-extension/core/parser.js
node --check gemini-extension/core/config.js
node --check gemini-extension/providers/gemini.js
node --check gemini-extension/popup.js
node tests/test_gemini_parse.js
node tests/test_static_guard.js
python -m py_compile bridge.py vscode_mcp.py
python -m unittest discover -s tests -p "test_*.py"
```

The Gemini parser/provider test runs against a sanitized, synthetic DOM contract
fixture in `tests/fixtures/`; it verifies current selectors and parsing behavior,
but is not a captured live Gemini page and cannot prove upstream DOM compatibility.
The headless layout test checks `#zs-root`, `hitInsideBar`, and `domMovesIn1s`
while the fixture composer is mutated. It does not execute the extension's
content-script placement loop. Keep the live Gemini checklist below for that.

The Python tests cover whole-word symbol references, bridge health response
validation, and health-tool availability without an active workspace.

## 2. DevTools diagnostic (before/after the bar fix)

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

## 3. Manual browser checklist

The changed UI is not live until the unpacked extension is reloaded. Use the
Gemini tab/account intended for this connector; do not change models or submit
a task that can read or edit files unless that task is explicitly intended.

### Reload and popup
- [ ] Open `chrome://extensions` and press **Reload** on Gemini Connector.
- [ ] Reload the Gemini tab; confirm exactly one connector bar appears.
- [ ] Confirm the toolbar icon is the new blue connector mark.
- [ ] Open the extension popup: product name/version, connection state, tool
  count, server list, and Reconnect / Restart / Resume / Settings are visible.
- [ ] With the bridge offline, the popup says to run `start.bat`; with it online,
  it shows connected state and bridge version.
- [ ] At a 340px-wide popup, no horizontal scrollbar or clipped controls appear.

### In-page bar and menu
- [ ] The bar sits above the Gemini composer and the composer remains usable.
- [ ] The bar shows the fixed **VS Code** target; no other AI/provider choices
  are listed.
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
- [ ] Check the console for new errors and verify there is no duplicate bar.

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
