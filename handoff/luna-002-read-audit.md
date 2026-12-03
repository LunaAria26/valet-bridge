# TASK C5 — Audit why a Gemini bootstrap reply is classified `start.noToolCall`

Repo: `<workspace>`
Read first: `AGENTS.md`, `PLAN.md` §10.4/§10.6/§11, then:
- `gemini-extension/providers/gemini.js` — `S` selectors (top, ~line 31),
  `itemText`, `classifyText`, `readAssistant`, `lastAssistant`, `getEditor`,
  `setEditorText`, `typeAndSend`.
- `gemini-extension/core/main.js` — `startSession` (~2502), `waitForResponse`
  (~503), the `start.noToolCall` branch (~2622).
- `gemini-extension/core/parser.js` — how a command block is detected.

## Context
Gemini Connector (Gemini-only fork of snapgentV3) sends its system prompt at
Start. The bridge log proves the send path and MCP calls work. The bootstrap
reply is then classified **`start.noToolCall`**, i.e. `waitForResponse` returned a
kind other than `"tool"`. The screenshot chat looked empty at the time.

The relevant kinds from `waitForResponse` are:
- `"empty"` — no reply text was READ (DOM selector drift → `message-content`
  not matched, or reply not rendered yet).
- `"text"` — reply read fine, but the model answered in prose (no JSON command).
- `"parse_error"` — a command-like block was found but rejected.
- `"timeout"`, `"context_limit"`, `"too_long"`, `"truncated"`, `"fallback_turn"`.

## Goal
Static audit (no browser) of the READ path and selectors:
1. Trace exactly how `readAssistant()`/`itemText()`/`classifyText()` extract a
   reply, and what each would return if Gemini's current DOM dropped
   `message-content` or wrapped it differently.
2. Check `waitForResponse`'s "new reply turn exists" gate (`lastAssistantId`,
   `assistantCount`, `reliableCounts`) for a case that returns `"empty"` even
   when a reply is on screen.
3. Confirm the parser expects the exact fenced-JSON shape the new generic prompt
   asks for (`{"command":"...","params":{...}}`), and flag any mismatch.
4. Produce a **ranked** list of plausible causes for `start.noToolCall`, each with
   the exact code lines, the symptom it would produce (`empty` vs `text`), and the
   minimal, safe fix.

## Constraints
- **Do not edit files.** Review only.
- **Do not guess DOM selectors.** If a selector is suspect, say which live value
  or fixture would confirm it; do not invent a replacement.
- Keep it short: max ~12 findings, ranked.

## Acceptance
- [ ] Each finding names file + line range and the `kind` it would produce.
- [ ] Explicit "most likely" pick with reasoning.
- [ ] No proposed multi-file refactor; minimal diffs only.
- [ ] State what single piece of live evidence would confirm the top pick.

## Return
Ranked findings, the top pick, the one live check needed, and open questions.
Update your claim/notes in `COORDINATION.md`; put a one-line result in `STATUS.md`.
