# Valet Bridge

Turn **Google Gemini** (`gemini.google.com`) into an agent that can read and edit
your VS Code workspace through a local MCP bridge.

It drives the normal Gemini web UI — no API key, no subscription.

> Release status: the local `v0.1.0` tag predates this development branch; the
> current source has not been published as a GitHub release. The Gemini loop was
> live-verified on 2026-12-04:
> Start → bootstrap → `list_commands` (30 tools) → read-only `get_workspace_info`
> round trip → Stop → page reload, with the composer left usable throughout. See
> `STATUS.md` for the evidence and `docs/TESTING.md` for the checklist.

## How it works

```
Gemini web chat  →  Valet Bridge extension  →  local bridge (:18613)  →  VS Code MCP / Word MCP
```

1. Open a fresh chat on `gemini.google.com`.
2. Select **VS Code** or **Microsoft Word** in the bar, then click **Start**.
3. Describe your task. Gemini replies with a JSON command in a code block.
4. The extension runs it through the bridge and pastes the result back.
5. Gemini continues until the task is done.

For an existing Word file, select **Microsoft Word**, click **Choose file**,
and select a `.doc` or `.docx` file in Word's native picker. **Start** remains
disabled until a document is selected. Canceling the picker leaves the current
document unchanged.

### Word report tools

The Word MCP source exposes 26 tools, including `apply_report_template`,
`append_blocks`, and `get_document_format`. After updating `word_mcp.py`, restart
the Word MCP server from the extension popup before using the new tools.

Available presets are `academic_id`, `academic_en`, and `business`.
`academic_id` applies the Indonesian report styles and keeps the document's
existing margins when `margins_cm` is omitted. After the document is created,
choose margins with the user and apply them using `set_page_setup` if needed.
For example, `academic_en` defaults to A4 and supports `paper: "Letter"`;
`append_blocks` can write headings, paragraphs, lists, tables, captions, and
page breaks in one validated request. Use `get_document_format` to inspect the
result rather than assuming Word applied every setting. Save As accepts `.doc`,
`.docx`, or `.pdf`; replacing an existing file requires the explicit
`overwrite: true` argument.

## Requirements

- Windows (this build), Chromium browser (Chrome/Edge/Brave).
- VS Code open on the folder you want the agent to work on.
- Microsoft Word desktop installed to use the Microsoft Word target.
- Python 3.9+ with `requirements.txt` dependencies to run `bridge.py` or use the Word target. Keep `python` on `PATH` for the configured Word MCP server; the bridge's source fallback uses the Windows Python Launcher (`py -3`).

## Install

1. Open `chrome://extensions` (or `edge://extensions`).
2. Enable **Developer mode**.
3. **Load unpacked** → select `gemini-extension/`.
4. For a source checkout or the Word target, install the Python dependencies with
   `python -m pip install -r requirements.txt`.
5. In a source checkout, copy `config.example.json` to `config.json`. Since
   executable files are not tracked in Git, change the `vscode` entry in
   `config.json` to run the Python server:

   ```json
   "vscode": {
     "command": "py",
     "args": ["-3", "vscode_mcp.py"],
     "env": {
       "VSCODE_WORKSPACE": "C:\\workspace\\your-project"
     }
   }
   ```

   Replace the example path with the folder VS Code has open. The `word` entry
   can stay as-is if Microsoft Word is installed; remove it if you do not need
   the Word target. `config.json` is local and ignored by Git.
6. Double-click `start.bat`. In a source checkout without `bridge.exe`, it runs
   `bridge.py` via `py -3`. Keep the window open.
7. Open `https://gemini.google.com/app`. The Valet Bridge bar appears above
   the composer.

`start.bat` sets the current Valet Bridge ID in the bridge's
`ZS_BRIDGE_ALLOWED_EXTENSION_IDS` allowlist. An unpacked extension's ID depends
on its folder path; if you move or reload it from another folder, verify its ID
in `chrome://extensions` and update `start.bat`. When the variable is empty,
the bridge retains legacy origin behavior and logs a security warning.

When the extension-ID allowlist is non-empty, the bridge accepts listed Chrome
extension IDs and exact origins configured in `ZS_BRIDGE_EXTRA_ORIGINS`; other
browser-extension schemes are rejected. An exact extra origin takes precedence
over the ID allowlist. An empty ID allowlist retains legacy acceptance of
Chrome, Mozilla, and Safari extension schemes. Requests without an Origin
header remain allowed for non-browser clients.

The model button opens Gemini's own account-specific model picker. The connector
does not maintain a separate list of AI providers or hardcode model availability.

## Coexistence with the Claude connector

The separate Claude connector runs on ports **17613/17614**. Valet Bridge
runs on **18613/18614**, so both bridges can run at the same time.

If that extension also injects on Gemini, avoid two bars by either:

- `chrome://extensions` → the Claude connector → Details → Site access → "On specific sites",
  and remove `gemini.google.com`; or
- use a separate browser profile for Valet Bridge.

## Troubleshooting

| Symptom | Fix |
|---|---|
| Bar missing | Extension disabled, or site access blocked. Reload the tab. |
| "Bridge offline" | Run `start.bat` and keep the window open. |
| Start disabled | Make sure VS Code has a workspace open and `start.bat` is running. |
| Gemini ignores commands | Remind it to use the JSON command format, or start a new chat. |
| Agent runs but nothing is typed into Gemini | Reload Valet Bridge from `chrome://extensions` (an older build hid the editor while the "working" cover was on), then reload the Gemini tab. |
| New UI is not visible | Reload Valet Bridge from `chrome://extensions`, then reload the Gemini tab. |
| Two bars appear | Disable Gemini site access for other extensions that inject a chat bar. |

## Known limitations (v0.1.0)

- The "thinking" branch: current Gemini builds surface reasoning in
  `<thinking-overlay>`, which sits outside `message-content`; the connector reads
  only `message-content`, so reasoning text is excluded structurally. The legacy
  `model-thoughts` selector is inert here. If a future build moves reasoning
  inside `message-content`, re-audit before trusting it.
- Behaviour depends on Gemini's own model picker; the connector does not pin a
  model. Model choice is account-specific and may change between sessions.
- The packaged tray application targets Windows. Executables are not committed
  to this repository; source checkouts can run `bridge.py` with Python 3.9+ and
  a source-based `config.json` as described above.
- `academic_en` does not add page numbers automatically. APA-style top-right
  numbering can be added explicitly with `insert_page_number` using
  `position="header"` and `align="right"`.
- `run_command` is unrestricted. On Windows it executes through `cmd.exe /c`,
  so shell metacharacters are interpreted; it is not constrained by the
  `run_project_script` script-name list. Treat page content as untrusted and
  supervise Gemini sessions that can invoke tools.
- MCP child processes inherit the bridge environment, with server-specific
  `config.json` values overlaid. Filtering is pending an owner-approved
  compatibility policy.
- `run_project_script` only allowlists script names; each script's
  `package.json` definition can execute arbitrary project code and is editable
  through workspace tools. It is not a sandbox.
- Workspace path checks and filesystem operations are separate, so a
  concurrently changed path can still create a time-of-check/time-of-use race.

## Development

Multi-agent workflow — read `AGENTS.md` first. Plan: `PLAN.md`.

## License

GPL-3.0-or-later. Valet Bridge is derived from
[snapgentV3](https://github.com/herdodp/snapgent-connector) by herdodp. The
bridge protocol, parser, and provider structure retain that project's lineage.
See `LICENSE` and `CHANGELOG.md`.
