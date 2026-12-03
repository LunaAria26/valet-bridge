# TASK D4 - Apply D2 prompt suggestions

Owner: Luna. Source: D2 review by Claude (see Handoff notes in COORDINATION.md).
File: `gemini-extension/core/config.js`, generic branch of `buildSystemPrompt` only (lines ~179-197). Do NOT touch the Roblox branch, parser.js, or the UI.
First: claim `gemini-extension/core/config.js` in COORDINATION.md (OpenCode's D1 claim is DONE, so it is free).

Note: the prompt is a JS template literal. Backticks and backslashes in new wording must be escaped there (e.g. \`, \\n).

## Must apply

1. Rules L190-191 (one command, no fake output). Replace both bullets with:
   `- Write exactly ONE command per reply, in one fenced json block, as the LAST thing in the reply. Then stop and wait for the extension's Output of '...' message. Never write that message yourself or guess a result.`

2. New rule (valid JSON). Add after the bullet above:
   `- Params must be valid JSON: escape \" as \\\" and line breaks as \\n inside strings; no comments, no trailing commas. Put file contents only inside the content/new_text strings, never in a second code block.`
   (In the final prompt text it should read: escape " as \" and line breaks as \n.)

3. Scope/destructive L194. Replace with:
   `- Stay inside the user's workspace and the files they named. Read a file before editing it; prefer edit_file/apply_patch over write_file for existing files. Ask for explicit confirmation before delete_file, overwriting an existing file, git_commit (unless the user asked for it), force push, git reset/checkout, or any run_command that deletes or moves many files, installs packages, or changes system settings.`

4. Errors L195. Replace with:
   `- On an error, read it and adjust the next command. If a needed tool is missing or the server is offline, retry once, then say so plainly and do not claim the task is done. Never claim success unless the tool result says it succeeded.`

## Minor

5. L187: replace the last sentence with: `After the result arrives, if the user already gave a task, start it; otherwise reply with ONE short sentence that you are ready.`
6. L184: after the JSON example block add: `(Replace exact_tool_name and params with a real tool and its real parameters.)`
7. L197: delete the `You are ${siteName}; ...` bullet (redundant with CONTEXT).

## Verify

- `node --check gemini-extension/core/config.js`
- Build the prompt once and confirm it parses and the example JSON in it still parses (same inline check as D3).
- Total added length should stay under ~200 words.

## Return

Mark D4 DONE in COORDINATION.md, release the config.js claim, and answer the open questions if you can: how parser.js handles file contents with triple backticks; whether Roblox TOOL_NOTES leak into VS Code commands; whether run_command uses a shell.
