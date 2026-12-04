# Gemini Connector

Turn **Google Gemini** (`gemini.google.com`) into an agent that can read and edit
your VS Code workspace through a local MCP bridge.

This is a Gemini-only fork of [snapgentV3](https://github.com/herdodp/snapgent-connector).
It drives the normal Gemini web UI — no API key, no subscription.

> Status: **v0.1.0**. The redesigned UI, narrow popup layout, and live VS Code MCP tool operations have been verified on Gemini (`Active Â· 28 tools`). See `STATUS.md`.

## How it works

```
Gemini web chat  →  Gemini Connector extension  →  local bridge (:18613)  →  vscode_mcp  →  workspace
```

1. Open a fresh chat on `gemini.google.com`.
2. Confirm the bar shows **VS Code**, then click **Start**.
3. Describe your task. Gemini replies with a JSON command in a code block.
4. The extension runs it through the bridge and pastes the result back.
5. Gemini continues until the task is done.

## Requirements

- Windows (this build), Chromium browser (Chrome/Edge/Brave).
- VS Code open on the folder you want the agent to work on.
- Python 3.9+ only if you run `bridge.py` instead of the bundled `bridge.exe`.

## Install

1. Open `chrome://extensions` (or `edge://extensions`).
2. Enable **Developer mode**.
3. **Load unpacked** → select `gemini-extension/`.
4. Double-click `start.bat`. Keep the window open.
5. Open `https://gemini.google.com/app`. The Gemini Connector bar appears above
   the composer.

The model button opens Gemini's own account-specific model picker. The connector
does not maintain a separate list of AI providers or hardcode model availability.

## Coexistence with snapgent

snapgent (used for Claude) runs on ports **17613/17614**. Gemini Connector runs on
**18613/18614**, so both bridges can run at the same time.

snapgent also injects on Gemini. To avoid two bars, either:

- `chrome://extensions` → snapgent → Details → Site access → "On specific sites",
  and remove `gemini.google.com`; or
- use a separate browser profile for Gemini Connector.

## Troubleshooting

| Symptom | Fix |
|---|---|
| Bar missing | Extension disabled, or site access blocked. Reload the tab. |
| "Bridge offline" | Run `start.bat` and keep the window open. |
| Start disabled | Make sure VS Code has a workspace open and `start.bat` is running. |
| Gemini ignores commands | Remind it to use the JSON command format, or start a new chat. |
| New UI is not visible | Reload Gemini Connector from `chrome://extensions`, then reload the Gemini tab. |
| Two bars appear | Disable Gemini site access for other extensions that inject a chat bar. |

## Development

Multi-agent workflow — read `AGENTS.md` first. Plan: `PLAN.md`.
