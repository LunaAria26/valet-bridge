# TASK D2 — Review the Gemini system prompt

Repo: `<workspace>`
Read first: `AGENTS.md`, `PLAN.md` §10.5, `gemini-extension/core/config.js`
(lines ~150–300, `buildSystemPrompt`).

## Context
Gemini Connector is a Gemini-only browser extension that drives Gemini through a local MCP bridge. The extension reads JSON
commands from Gemini's reply and executes them through a local MCP bridge. The
model must emit exactly one command per reply, in a fenced code block, and wait
for the result.

The Roblox-specific branch of `buildSystemPrompt` is dead code for this build
(the only target is `vscode`). The active branch is `targetServer !== "roblox"`.

## Goal
Review the **generic VS Code branch** of `buildSystemPrompt` for:
1. Ambiguity that would make Gemini emit two commands, no command, or malformed JSON.
2. Redundancy that wastes context (Gemini free tier is limited).
3. Missing rules that matter for file/terminal work (scope, destructive commands,
   error handling, "wait for result").
4. Any leftover Roblox/Luau wording that could confuse the model.

## Constraints
- **Do not edit files.** This is a review only.
- Return a short list: issue → exact suggested wording.
- Keep suggestions concise; the prompt must stay short.
- Do not propose a rewrite of `core/parser.js` or the UI.

## Acceptance
- [ ] Every suggestion names the line/phrase and a replacement.
- [ ] No suggestion increases the prompt by more than ~200 words total.
- [ ] You explicitly say whether the current prompt is safe to ship as-is.

## Return
Summary (≤10 bullets), then "ship as-is?" yes/no, then open questions.
