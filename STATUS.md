# STATUS — append-only work log

Newest entry on top. Format:
`## YYYY-MM-DD HH:MM — Agent — Task (STATUS)`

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
