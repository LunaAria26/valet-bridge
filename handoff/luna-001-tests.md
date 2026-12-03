# TASK C4 — Gemini provider tests from a DOM fixture

Repo: `<workspace>`
Read first: `AGENTS.md`, `PLAN.md` §10.4 and §11, `gemini-extension/providers/gemini.js`.

## Context
The provider scrapes Gemini's Angular DOM. Selectors are the fragile part:
`user-query`, `model-response`, `message-content`, `model-thoughts`,
`.ql-editor[contenteditable]`, `input-area-v2`, and `mat-icon[fonticon]`
(`arrow_upward` / `stop` / `mic`).

## Goal
Create `tests/test_gemini_parse.js` that:
1. Loads a saved DOM fixture from `tests/fixtures/gemini-*.html` (jsdom or a
   minimal hand-written DOM shim).
2. Instantiates the provider in a sandbox (the file is an IIFE assigning
   `ZSProvider`).
3. Asserts:
   - `isUserItem` / `isAssistantItem` classify the right nodes.
   - `readAssistant()` returns only `<message-content>` text, never
     `<model-thoughts>`.
   - `lastAssistant()` returns the newest `<model-response>`.
   - `getEditor()` ignores `#zs-root`.
   - `conversationKey()` returns `""` for an empty chat.

## Constraints
- Do not modify `providers/gemini.js` or `core/*`.
- If no fixture exists yet, write the test to skip gracefully with a clear
  message, and list what fixture is needed.
- Add a `tests/package.json` only if a dependency is unavoidable; prefer zero
  dependencies.

## Acceptance
- [ ] `node tests/test_gemini_parse.js` runs and reports pass/skip.
- [ ] Test fails loudly if the thinking text leaks into the reply.
- [ ] No network access.

## Return
Files added, command output, and any selector assumptions that need live proof.
