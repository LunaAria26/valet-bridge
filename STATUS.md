# STATUS — append-only work log

Newest entry on top. Format:
`## YYYY-MM-DD HH:MM — Agent — Task (STATUS)`

---

## 2026-12-04 14:20 — Luna — LUNA-006 scoped commit (PASS; GATE-A PENDING)

- Created commit `57d8ff2` for the explicitly selected 23 LUNA-006 files.
  Earlier unrelated frontend/handoff changes in the shared worktree were left
  untouched and remain uncommitted.
- Final validation before commit passed: `npm test` (46 Python tests plus
  static/parser/provider/layout checks), Python compilation, syntax checks for
  all seven extension JavaScript files, prompt snapshot comparison, and
  `git diff --check`.
- GATE-A remains pending: no bridge rebuild/restart or production binary change
  was performed. GATE-B decisions remain unchanged; Word/browser live checks
  still require the user.

## 2026-12-04 14:15 — Luna — LUNA-006 F3/F5 and approved persona follow-up (PASS; GATE-A PENDING)

- Set the user-verified unpacked extension ID in `start.bat`, documented the
  folder-path dependency in `README.md`, and added a static regression check.
  The source allowlist is not active in production until the approved staging
  build/restart gate; no binary or production service was changed.
- Following Sensei's explicit choice, updated the shared prompt to an original,
  generic tactical/service-minded persona without the named character or
  organization. Captured VS Code/Word prompt baselines (2,814/2,817 chars);
  comparison verified the approved voice bullet is the only change
  (2,972/2,975 chars; 468 words). Live Gemini behavior remains unverified.
- F5: moved 57 older entries verbatim to `docs/STATUS_ARCHIVE.md`; seven
  existing entries remain below this new entry. Exact source reconstruction
  passed, and the original is backed up under `tmp/luna006-status-archive-backup-20261204/`.
- Validation passed: `npm test` (46 Python tests plus static/parser/provider/
  layout checks), `python -m py_compile` for changed Python modules/tests,
  `node --check` for all seven extension JS files, prompt snapshot comparison,
  and `git diff --check`.
- Still pending: GATE-A rebuild/restart, GATE-B policy decisions, user-only
  live Word/browser checks, and the approved scoped commit.

## 2026-12-04 14:09 — Luna — LUNA-006 F6 read-only audit (PASS; F5 pending approval)

- Read the requested prompt, parser, Gemini provider, popup, CSS, and README
  files; did not edit source during this phase. New finding F6-01 is recorded
  in `handoff/luna-006-findings.md`: the prompt includes Sensei/saya and the
  requested tone, but omits Asuma Toki / C&C agent 04 identity and maid/tactical
  role. Verified by source read and search; live persona behavior remains
  unverified.
- No other new verified actionable findings. Previously recorded LUNA-005
  selector/CSS/temp-retention items were not repeated.
- `git diff --check` passes (Git reports existing LF-to-CRLF working-tree
  warnings only).
- **F5 pending explicit approval:** `STATUS.md` remains append-only; no entries
  were moved or deleted. GATE-A/GATE-B/GATE-C also remain pending; no build,
  production restart, policy decision, or commit was performed.

## 2026-12-04 14:07 — Luna — LUNA-006 F4 fixes (PARTIAL; GATE-A pending)

- B4: `edit_file` and `apply_patch` now read UTF-8 with `newline=""`, reject
  invalid UTF-8 before writing, and preserve line endings on write. `write_file`
  also writes with `newline=""`. Added LF/CRLF and invalid-UTF-8 tests.
- B5: removed `liveKeys` and the unused scroll-tracker `size()` method after
  verifying there were no callers; this prevents the Set retaining keys that
  the WeakMap was meant to release.
- B6: removed four unsupported fast-request names and the unreferenced
  `server_changed` handler; updated provider-specific comments. Ping and socket
  connection logic were not changed.
- H2: popup badge now follows the stored Word/VS Code target and listens for
  storage changes. Source catalogs report 30 VS Code tools and 26 Word tools;
  README and testing checklist use those same counts. H3: host permissions
  were left unchanged because loopback HTTP/WebSocket access and temporary
  bridge ports need testing before narrowing. B7: documented Python PATH needs
  without modifying ignored `config.json`.
- Validation passed: `npm test` (46 Python tests plus static/parser/provider/
  layout checks), `python -m py_compile` for changed Python modules/tests,
  `node --check` for changed JS/tests, catalog count check (30/26), and
  `git diff --check`.
- **GATE-A pending:** no `vscode_mcp.exe` rebuild, extension reload, or bridge
  restart was performed. Live UTF-8/line-ending tool use and popup badge
  behavior remain pending user verification.

## 2026-12-04 14:04 — Luna — LUNA-006 F3-S3 + S1 source (PARTIAL; GATE-A pending)

- `open_document` now rejects non-`.doc`/`.docx` paths. Save As accepts only
  `.doc`, `.docx`, and `.pdf`, selects Word's documented save format for each,
  refuses existing files by default, and requires `overwrite=true` to replace
  one. Added focused COM-mock coverage for validation, file formats, overwrite,
  tool schema, and dispatch.
- Added `ZS_BRIDGE_ALLOWED_EXTENSION_IDS` parsing and Chrome extension-origin
  enforcement to `bridge.py`. With an empty list, existing origin behavior is
  preserved and startup logs a security warning. Tests cover allowed/denied
  Chrome extension IDs, missing Origin, empty-list compatibility, and malformed
  extension origins.
- Updated README and manual testing guidance. Microsoft Learn confirms
  `wdFormatDocument=0`, `wdFormatDocumentDefault=16`, and `wdFormatPDF=17`.
- Validation passed: `npm test` (42 tests), `python -m py_compile` for bridge,
  both MCP servers, presets, and changed Python tests; `git diff --check`;
  Pylance signature compatibility reports all 6 call sites compatible.
- **GATE-A pending:** no binary rebuild or production restart was performed.
  The handoff-proposed extension ID could not be verified because browser
  automation blocks `chrome://extensions`; therefore `start.bat` was not
  changed to avoid locking out the active extension. Confirm the ID before
  setting `ZS_BRIDGE_ALLOWED_EXTENSION_IDS` there.
- **GATE-B pending:** S2 `run_command` policy remains untouched; `academic_id`
  margins remain explicit-only. Word COM behavior remains LIVE TEST PENDING.

## 2026-12-04 14:00 — Luna — LUNA-006 F2 Word report tools (PARTIAL; GATE-B pending)

- Added table input validation/string conversion, optional header/style/width/
  AutoFit controls, `in_table` paragraph metadata, and explicit protection
  against editing/deleting table paragraphs without `allow_table=true`.
- Added `word_presets.py` plus 10 Word tools: `apply_report_template`,
  `append_blocks`, `get_document_format`, and the seven requested page/style/
  paragraph/TOC/field operations. Built-in style IDs, page size/orientation,
  alignments, line spacing, `wdWithInTable`, automatic font color, language IDs,
  page breaks, and page-number alignment were checked against Microsoft Word
  VBA documentation. `academic_id` intentionally has no implicit margin value:
  calls require explicit margins until Sensei resolves GATE-B.
- Updated Word tool categories without editing prompt text. Updated the
  document chooser/use guidance, Word reporting docs, and an exact 26-tool
  catalogue regression check. The audit brief said `test_static_guard.js`
  already asserted 16 Word tools; the file actually had no such count check,
  so the check was added there rather than adjusted.
- Validation passed: `npm test` (30 Python tests), `python -m py_compile
  bridge.py vscode_mcp.py word_mcp.py word_presets.py`, JS syntax checks for
  `core/config.js` and `tests/test_static_guard.js`; VS Code and Word prompts
  remain byte-for-byte identical to Phase 0 snapshots (2,814 / 2,817 chars).
- **LIVE TEST PENDING:** Word COM behavior, layout, actual tool catalogue after
  `restart_mcp`, and proofing language have only COM-mock/source coverage.
- **GATE-B pending:** confirm the default `academic_id` margins (proposed
  4/3/3/3 cm) before making them automatic. Continue other ungated phases.

## 2026-12-04 13:54 — Luna — LUNA-006 F2-A table and paragraph safety (PASS)

- Hardened `insert_table`: validates dimensions and all table data before
  activating Word, decodes JSON-string data, stringifies scalar cells, requires
  exact column counts, and supports a bold header, table style, column widths,
  and AutoFit control.
- `read_paragraphs` now reports `in_table`; `edit_paragraph` and
  `delete_paragraph` refuse table paragraphs unless `allow_table=true`.
- Added 8 focused COM-mock tests in `tests/test_word_mcp_tables.py`.
- Validation passed: focused unittest (8), `npm test` (17 Python tests total),
  and `python -m py_compile bridge.py vscode_mcp.py word_mcp.py`.
- No Word application was modified; live Word UI checks remain pending.
- Next: implement F2's format/apply and block tools without changing prompt
  text; `academic_id` default margins remain gated on Sensei's decision.

## 2026-12-04 13:51 — Luna — LUNA-006 F1 baseline (PASS; no code changes)

- Recorded the existing working tree before work: tracked modifications already
  included `.github/copilot-instructions.md`, `README.md`, `bridge.py`,
  `docs/TESTING.md`, `gemini-extension/` core/background/provider/CSS files,
  several handoff documents, `requirements.txt`, `start.bat`, and
  `tests/test_parser.js` / `tests/test_static_guard.js`; untracked files included
  the LUNA-005/LUNA-006 handoffs, `word_mcp.py`, and
  `tests/test_word_mcp_dialog.py`. None were reverted or cleaned.
- Baseline passed: `npm test` (static guard, 16 parser assertions, two Gemini
  fixtures, layout fixture, and 9 Python tests); `python -m py_compile
  bridge.py vscode_mcp.py word_mcp.py`; `node --check` for all seven extension
  JavaScript files (`background.js`, `core/main.js`, `core/parser.js`,
  `core/config.js`, `providers/gemini.js`, `popup.js`, `core/guard.js`).
- Read the required Word dialog, bridge-health, and VS Code MCP tests. In
  `vscode_mcp.py` file operations, `read_file` / `edit_file` use
  `errors="replace"` and `write_file` / `edit_file` use `Path.write_text`
  defaults; this confirms the B4 code path to address in F4, subject to GATE-A
  before rebuilding the executable.
- Added the LUNA-006 claim for F1 bookkeeping only. No source code changed.
- Next: F2 Word tools and report presets; confirm the academic preset's
  `academic_id` margins before implementing that preset (GATE-B).

## 2026-12-04 13:15 — Luna — Gate Word Start on document selection (PASS; LIVE TEST PENDING)

- Word **Start** now stays disabled and the status explains that a document
  must be chosen first. `startSession()` independently rejects Word bootstrap
  without a document, so bypassing the button cannot start the session.
- Selecting a document refreshes the Start gate. Added static regression
  assertions and a manual browser checklist item. Selection is page-local;
  after a reload, choose the document again.
- Validation passed: `node --check gemini-extension/core/main.js` and
  `npm test` (static guard, parser, Gemini fixture, browser-layout, and 9 Python
  tests).
- Live test pending: reload the extension, select Microsoft Word, confirm Start
  is disabled before choosing a document and enabled afterward. No bridge or
  production service was restarted.
