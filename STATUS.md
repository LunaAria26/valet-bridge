# STATUS — append-only work log

Newest entry on top. Format:
`## YYYY-MM-DD HH:MM — Agent — Task (STATUS)`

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
