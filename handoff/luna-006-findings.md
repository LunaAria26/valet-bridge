# LUNA-006 F6 — New audit findings

Read-only review of `gemini-extension/core/main.js`, `core/config.js`,
`core/parser.js`, `providers/gemini.js`, `popup.js`, `overlay.css`, and
`README.md`. This records only findings not already covered by
`handoff/luna-005-independence-audit.md`; no source changes were made during F6.

## Finding

### F6-01 — Active prompt omits the requested Asuma Toki identity

- **Severity:** Low — persona/UX requirement mismatch.
- **Evidence:** `gemini-extension/core/config.js:217-228` builds the active
  system prompt. It specifies addressing the user as Sensei, referring to the
  agent as saya, and using a calm professional tone, but does not identify the
  assistant as Asuma Toki / C&C agent 04 or include the requested maid/tactical
  role. A workspace search found no Asuma Toki identity text in the active
  prompt or Gemini provider.
- **Verification:** Confirmed by source read and text search; no live Gemini
  response was used to verify persona behavior.
- **Resolution:** After the audit, Sensei approved an original generic
  tactical/service-minded persona without the named character or organization.
  The active prompt was updated and compared against both VS Code and Word
  snapshots; only the approved voice bullet changed. Live Gemini behavior is
  still unverified.

## Review outcome

No other new, verified actionable findings were established in this pass.
Provider-specific CSS/selector observations and temporary-file retention are
omitted because they are already recorded in the LUNA-005 audit.
