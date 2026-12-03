# Testing — Gemini Connector

Two layers: automated syntax checks (any agent) and manual browser tests (user).

## 1. Automated (no browser)

```powershell
node --check gemini-extension/background.js
node --check gemini-extension/core/main.js
node --check gemini-extension/core/parser.js
node --check gemini-extension/core/config.js
node --check gemini-extension/providers/gemini.js
node --check gemini-extension/popup.js
python -m py_compile bridge.py vscode_mcp.py
```

Expected: no output, exit code 0.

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

## 3. Manual checklist

### Bridge
- [ ] `start.bat` stays open, prints `listening on ws://127.0.0.1:18613`.
- [ ] Popup shows "Connected" with bridge version.
- [ ] snapgent bridge on 17613 still runs (if using Claude at the same time).

### Bar
- [ ] Bar appears above the Gemini composer.
- [ ] Target dropdown opens and lists `vscode`.
- [ ] Start is clickable.
- [ ] ⋯ menu opens.
- [ ] Discord / hide buttons respond.

### Loop
- [ ] Click Start on a **fresh** chat.
- [ ] System prompt is typed and sent (visible in chat).
- [ ] Gemini replies with one JSON command.
- [ ] Bridge log shows the tool call.
- [ ] Result appears back in the chat as `Output of '...'`.
- [ ] Gemini continues with the next command.
- [ ] Stop halts the loop; composer is usable again.
- [ ] Reloading the page does not leave the composer locked.
- [ ] A large result does not freeze the page (truncation).

## 4. Where to look when it fails

| Stage | Evidence |
|---|---|
| Bridge down | `logs/bridge_debug.log`, popup status |
| Bar not clickable | §2 diagnostic |
| Send failed | `[zs-diag]` console entries, `send.*` events |
| Gemini ignored the command | the assistant turn text; check prompts |
| Parser failed | console `[zs-diag]` parse events |
| MCP tool failed | bridge log `[call]` / `<-` lines |
