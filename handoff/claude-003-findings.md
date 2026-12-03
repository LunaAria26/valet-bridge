# FINDINGS - answers to the D2/D4 open questions

Owner: Claude (read-only audit, 12-04). No code was changed.
Scope read: gemini-extension/core/main.js, core/config.js, core/parser.js, providers/gemini.js, vscode_mcp.py.

## 1. Roblox TOOL_NOTES leak into VS Code? NO

- TOOL_NOTES keys are Roblox-only (execute_luau, multi_edit, inspect_instance, script_read, ...). None match the 28 VS Code commands, so the lookup at `core/main.js:1274` (`ZS.TOOL_NOTES[bareToolName(t.name)]`) is always empty for VS Code.
- `bareToolName` (`main.js:999`) only takes the segment after the last `/`. VS Code names contain no `/`, so they pass through unchanged.
- `memoryNudge()` (Roblox ServerStorage/multi_edit text) has one caller, `main.js:1877`, gated by `selectedTargetId === "roblox"`. Not sent for VS Code.
- `toolsReminder` uses the active target name and server id. Safe.

## 2. Does run_command use a shell? PARTLY (Windows only)

- `vscode_mcp.py:506-513`: on Windows (`os.name == "nt"`) it runs `["cmd.exe", "/c", command, *args]`; elsewhere `[command, *args]` directly.
- `_run_process` (`vscode_mcp.py:156`) uses `shell=False`, cwd locked to the workspace root, timeout 30s, output truncated to MAX_FILE_CHARS.
- Consequence: on Windows, cmd.exe can interpret metacharacters (& | > ^ %) in `command` or `args`. There is no allowlist (unlike run_project_script).
- Suggested (owner decides): keep as designed but document the risk, or reject metacharacters in `command`/`args` on Windows. The D4 prompt rule already asks for confirmation before risky run_command calls.

## 3. File contents with triple backticks: NOT HANDLED (unverified live)

- Reply text is read via `textWithout()` (`providers/gemini.js:80`), a DOM text-node walk. Gemini renders each fence as a `<code-block>`, and command JSON survives in `textContent` (comments at `gemini.js:709-714`).
- No handling of nested fences was found in core/: no `\x60`, no fromCharCode, no backtick-substitution. The only related code is `stripCodeChrome` (`parser.js:49`), which strips a leading `json`/`Copy` label.
- `config.js:214` requires commands inside a fenced block but says nothing about fences inside file content.
- Risk: write_file/create_file with Markdown content containing a triple-backtick fence may make Gemini split the `<code-block>`, dropping the inner backticks and corrupting the JSON or truncating the file.
- Needs a live test before treating it as a confirmed bug.

## Suggested follow-ups (not claimed)

1. B4 live test: ask Gemini to write_file a .md containing a fenced block; check the file on disk.
2. If it fails: prompt rule telling the model to avoid triple backticks inside file content, or encode them in a way parser.js can decode. Needs a config.js/parser.js claim.
3. Decide on the run_command metacharacter policy.
