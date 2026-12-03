# F1 inventory — frontend redesign

## Scope and method

Read-only inventory for the F1 gate. Searched the workspace case-insensitively for `roblox`, `luau`, `studio`, `blender`, `sketchfab`, `effectcraft`, `figcraft`, `addon`, `degraded`, `list_mcp_servers`, `memoryNudge`, `datamodel`, `execute_luau`, `multi_edit`, and `screen_capture`. Read `core/main.js` in bounded line ranges, then cross-checked the UI hooks against `overlay.css`, `popup.html`, and `popup.js`. No source code was changed.

Disposition labels:

- **AMAN-HAPUS** — removable only after the stated dependency/reference check passes.
- **BUTUH-HATI-HATI** — coupled to runtime behavior, protected by the handoff, or historical context; do not remove as a standalone text cleanup.

## 1.1 Roblox / other-target references, grouped by source

| File | A — comments only | B — text shown to user/model | C — logic / protocol | D — UI, icon, or CSS | Disposition |
|---|---|---|---|---|---|
| `gemini-extension/core/config.js` | Tool-category comments describe Roblox-only categorization and prompt branches. | The `targetServer === "roblox"` prompt includes Roblox Studio, Blender/Sketchfab examples, Luau/execute instructions, `list_mcp_servers`, and project-memory guidance. | `toolCategory()` maps Roblox command names to `read`, `edit`, `screen`, `generate`, `roblox`, or `tool`; `buildSystemPrompt()` has a separate Roblox branch and generic non-Roblox branch. `memoryNudge()` remains Roblox-specific. | `roblox` category is consumed by chip icon selection in `core/main.js`. | **BUTUH-HATI-HATI** — retain the generic VS Code prompt and parser-compatible behavior; remove the Roblox branch only as a coherent, tested unit. |
| `gemini-extension/core/main.js` | Numerous comments discuss Studio, Roblox, Luau, Blender/addons, `screen_capture`, `multi_edit`, and `list_mcp_servers`; many explain loop/recovery fixes. | Status and error text includes Studio/Roblox availability, degraded start, “Roblox offline”, place/Studio instructions, model feedback for `execute_luau`, and tool-list text. | Target checks and status accounting are interleaved with startup, active tool counts, offline/degraded operation, `list_mcp_servers`, Roblox default-server selection, Luau argument/error handling, tool filtering, memory nudges, and image detection. Relevant clusters include 988–1307, 1353–1500, 1728–1877, 3734–3860, 4162–4496. | `ICONS.roblox` at 2667; chip categories and states; menu/target controls; `.zs-*` component hooks. `screen` may also be assigned from observed image results, independently of a Roblox tool name. | **BUTUH-HATI-HATI** — the most coupled file. Do not remove branches by keyword-only search; preserve loop, parser, send/read/retry, tool-result, and aggregate tool-count behavior. |
| `gemini-extension/background.js` | Comments document Roblox Studio health and degraded/addon scenarios. | Returns status fields consumed by the UI; the primary user-facing Studio wording is assembled in `core/main.js`. | `studio_status` request/response, Studio/app/process state, server status cache and health refresh. The `list_mcp_servers` capability is in the request list. | No icon or CSS implementation. | **BUTUH-HATI-HATI** — state transport is shared with the bridge and UI; verify message shape before any cleanup. |
| `gemini-extension/core/parser.js` | Comments explain `execute_luau`, `datamodel_type`, and `multi_edit` parsing cases. | Parse/format error behavior can reference `execute_luau` indirectly through the model feedback path. | Parses the Lua marker form and JSON-wrapped `execute_luau`; fills/normalizes datamodel metadata and command extraction. | None. | **BUTUH-HATI-HATI** — protected/read-only per handoff except a demonstrated parser bug. |
| `bridge.py` | Comments describe Studio status. | No frontend copy; exports status/tool data used by the extension. | `studio_status`, Roblox server lookup, process probing, and calls to `get_studio_state`. | None. | **BUTUH-HATI-HATI** — protected bridge file; do not edit in this redesign. |
| `gemini-extension/overlay.css` | Comments mention Roblox target ordering, degraded mode, and old layout behavior. | No runtime copy beyond comments. | No JavaScript logic. | `#zs-action[data-kind="start-degraded"]` styles degraded start (250–256). `.zs-mcp-item-primary` styles the old primary Roblox MCP row (619–622). Other `.zs-*` rules style shared layout and chips. | **BUTUH-HATI-HATI** — remove only selectors proven unused after their markup/logic is removed; shared styles must remain. |
| `gemini-extension/providers/gemini.js` | The `screen_capture` reference is in a provider comment (around 757); there is also a comment referencing the legacy `#zs-set-text` control (around 120). | No matching active user/model copy found by the F1 search. | No matching Roblox/target logic found by the F1 search; provider selectors and hooks are out of scope. | The `#zs-set-text` mention is comment-only; leave the provider file unchanged. | **BUTUH-HATI-HATI** — provider is protected; do not edit selectors or provider behavior. |
| `COORDINATION.md`, `STATUS.md`, `PLAN.md`, `handoff/LUNA_FRONTEND_REDESIGN_PLAN.md`, `handoff/claude-002-prompt.md`, `handoff/claude-003-findings.md`, `handoff/luna-003-apply-d2.md` | Historical/task notes contain target terms and previous decisions. | Some handoff/plan text quotes old prompts and UI messages; these are not active UI strings. | They document architecture, constraints, and prior validation. | None. | **BUTUH-HATI-HATI** — preserve as audit history and specification; update only the normal coordination/status records required by the current phase. |

Search did not find matches for these terms in the current `README.md`, popup source, VS Code MCP tool definitions, or test source. That is not evidence that protected bridge/parser/provider behavior is safe to change.

### Cleanup notes

- **AMAN-HAPUS after verification:** isolated obsolete comments or unused CSS only after the corresponding runtime behavior is removed and a reference search proves there are no consumers.
- **BUTUH-HATI-HATI:** every target-selection, bridge-status, parser, execution, degraded-mode, tool-count, and image-result branch above. Keep aggregate tool counts and the connected-server data contract until tests prove the replacement.
- The legacy CSS block around `overlay.css:589–643` (`zs-set-*`, old MCP list classes) has no corresponding current markup found in `core/main.js`; `providers/gemini.js` has a comment mentioning `#zs-set-text`. Treat it as a **candidate stale style block**, not a confirmed deletion, until its remaining consumers and light-theme rules are checked in the cleanup phase.

## 1.2 UI map and DOM hooks

### Main UI behavior and source ranges

| Component / behavior | `core/main.js` | Related `overlay.css` |
|---|---:|---:|
| SVG icon map and `iconFor()` | 2664–2680 | Icon dimensions inherit `currentColor`; chip icon styling at 1022–1031 |
| Tool-call chip renderer and expand/collapse state | 2795–3030; later classification/repaint paths around 3028–3364 | Masking and injected-turn styles 780–868; chip/card structure, state, and animations 969–1200; theme variants 1349 onward |
| Root/bar/menu construction and hide/show handlers | 3493–3675 | Root/bar/layout and responsive rules 4–378; menu/target menu/settings 382–640 |
| Target list and target dropdown | 3795–3840 | `#zs-target*`, `.zs-target-*`, `.zs-target-wrap` 286–327 |
| MCP settings and skills import/settings popups | 3853–4037 | `.zs-mcp-*`, `.zs-skill-*`, `.zs-gear` 473–588 |
| Switch-AI menu | 4039–4085 | `.zs-menu-*`, `.zs-site-*`, `.zs-sec-label*` 382–472 |
| First-time setup card | 4087–4155 | `#zs-setup*`, `.zs-setup-*` 1246–1310 |
| Status decision and visible state text | `renderBar()` 4162–4368; bridge state handling `setStatus()` 4369 onward | `#zs-state`, `.zs-state-txt`, `.tone-*`, action/stop states 219–285 |
| Unstable-provider pill | creation in `build()` around 3554; positioning `placeUnstable()` 4674–4687 | `#zs-unstable` 167–185 |
| Collapsed status-card position | hide/show handlers around 3565–3600; `placeDot()` 4689–4698; `placeBar()` 4700 onward | `#zs-bar-hide`, `#zs-dot` 187–216 |
| Toast, banner, input cover, screen capture preview | 4918–5058 and 5061–5125 | Toast 1201 onward; input-cover/setup and related styles 650 onward; confirm preview/banner selectors by searching their names before styling changes |

The hide control collapses the status bar to a floating dot and persists the preference in extension storage. No drag/pointer-based movement handler was found; do not treat “drag” as an existing interaction.

### IDs created by `core/main.js`

`zs-diag-log`; `zs-root`; `zs-bar`; `zs-state`; `zs-action`; `zs-stop`; `zs-target`; `zs-target-btn`; `zs-target-name`; `zs-switch`; `zs-switch-name`; `zs-bar-hide`; `zs-dot`; `zs-menu`; `zs-target-menu`; conditional `zs-unstable`; `zs-mcp-pop`; `zs-bg-sessions`; `zs-remote-commands`; `zs-skill-file`; `zs-skill-text`; `zs-skill-cancel`; `zs-skill-review`; `zs-skill-back`; `zs-skill-global`; `zs-skill-confirm`; `zs-skill-import`; `zs-skills-msg`; `zs-mcp-settings`; `zs-skills-settings`; `zs-setup`; `zs-setup-head`; `zs-setup-logo`; `zs-setup-tag`; `zs-setup-sub`; `zs-setup-steps`; `zs-setup-link`; `zs-setup-copy`; `zs-setup-dismiss`; `zs-input-cover`.

The separate extension popup has stable IDs `ver`, `dot`, `state`, `tools`, `servers`, `reconnect`, `restart`, `resume`, and `settings`; `popup.js` queries these directly. Preserve all nine IDs and their message flows.

### Main UI class hooks created/used

- Bar/provider/layout/status: `zs-prov-*`, `zs-site-*`, `zs-bar-inline`, `zs-bar-inside`, `zs-bar-anchored`, `tone-*`, `zs-state-warn`, `zs-state-txt`, `zs-spin`, `zs-flash`.
- Target/menu: `zs-target-wrap`, `zs-target-opt`, `zs-target-cur`, `zs-menu-head`, `zs-menu-logo`, `zs-menu-sec`, `zs-menu-note`, `zs-sec-label`, `zs-sec-label-row`, `zs-site-grid`, `zs-site-opt`, `zs-site-here`, `zs-site-name`, `zs-site-host`, `zs-site-badge`, `zs-site-go`, `zs-gear`.
- MCP/skills: `zs-mcp-pop-card`, `zs-mcp-pop-head`, `zs-mcp-pop-close`, `zs-mcp-pop-note`, `zs-mcp-pop-list`, `zs-mcp-row`, `zs-mcp-row-info`, `zs-mcp-row-name`, `zs-mcp-row-meta`, `zs-mcp-check`, `zs-mcp-toggle`, `zs-skill-row`, `zs-skill-dim`, `zs-antislop-check`, `zs-skill-check`, `zs-gskill-install`, `zs-gskill-del`.
- Tool/result cards: `zs-chip`, dynamic `cat-*`, `zs-chip-head`, `zs-chip-ic`, `zs-chip-tx`, `zs-chip-dt`, `zs-chip-cv`, `zs-chip-body`, `zs-chip-enter`, `zs-hidden`, `zs-hidden-part`, `zs-tool-hide`, `zs-cmd-mask`; execution/state classes include `run`, `done`, `err`, `result`, `sys`, `idle`, and `open`.
- Other notices: `zs-banner`, `zs-banner-t`, `zs-banner-m`, `zs-banner-acts`, `zs-banner-x`, `zs-banner-reload`, `zs-stale`, `zs-toast`, `show` (toast visibility), `zs-cover-spin`, `zs-cover-main`, `zs-cover-sub`, `zs-shot`, `zs-shot-hdr`, `zs-shot-ttl`, `zs-shot-x`, `zs-shot-body`, `zs-shot-img`.

Some class names are composed at runtime (`tone-${toneClass}`, `zs-prov-${P.id}`, `zs-site-${P.id}`, `cat-${category}`); keep both the producer and corresponding CSS consumers in sync. Class names such as `zs-chip` and `zs-mcp-*` are used for DOM discovery/event delegation as well as styling.

Other non-`zs-` state classes include `tone-standby`, `tone-active`, `tone-warn`, `tone-noagent`, `tone-starting`, chip phases `run`/`done`/`err`/`result`/`sys`/`idle`, and banner `limit`. The action button's `data-kind` values include `start` and `start-degraded`.

`popup.html` owns an independent inline stylesheet: `.wrap`, `.ver`, `.badge`, `.card`, `.status`, `.dot` and its `ok`/`warn`/`bad` variants, `.status-text`, `.actions`, `.full`, `.ghost`, `.hint`, plus the popup element IDs above. `popup.js` updates status text using `textContent` and keeps the Reconnect/Restart/Resume/Settings runtime-message flows.

## 1.3 Tool-category references and proposed VS Code mapping

`ZS.toolCategory()` is defined in `gemini-extension/core/config.js:23`; main call sites include error, run/result, and history/repaint chip paths around `main.js:1728`, `1750`, `2149`, `3028`, and `3091`. Its current names/categories are Roblox-oriented (`read`, `edit`, `screen`, `generate`, `roblox`, fallback `tool`). `ICONS` maps those categories to inline SVG in `main.js:2667`. CSS uses a neutral common chip surface and execution-state colors; category is reflected through `cat-*` and `--cat`, not a set of fully independent category palettes.

For the 28 actual tools in `vscode_mcp.py:TOOLS`, use these future visual categories:

| Category | VS Code MCP tools |
|---|---|
| `read` (9) | `get_workspace_info`, `get_project_info`, `list_dir`, `list_tree`, `read_file`, `read_files`, `read_file_lines`, `get_file_info`, `get_file_outline` |
| `search` (2) | `find_files`, `search_files` |
| `edit` (8) | `create_file`, `write_file`, `edit_file`, `create_directory`, `move_file`, `copy_file`, `delete_file`, `apply_patch` |
| `run` (3) | `run_command`, `run_project_script`, `run_tests` |
| `git` (6) | `git_status`, `git_diff`, `git_log`, `git_branches`, `git_add`, `git_commit` |

Total: 28. No current VS Code tool maps naturally to `roblox` or `generate`; `screen` should remain reserved for actual image-returning tools/results, not inferred from a VS Code tool name. Keep the generic `tool` fallback for unknown/custom tools. `list_commands` is the current extension/bridge protocol entry point; it is not one of the 28 tools declared in `vscode_mcp.py`.

## 1.4 Whole-file candidates

No whole file was proven unused in the workspace from this inventory:

- `gemini-extension/icon.png` is referenced by `manifest.json` for extension and action icons.
- `bridge.exe` is invoked by `start.bat`; `vscode_mcp.exe` is referenced by the project configuration/documentation.
- `tests/test_gemini_parse.js` is run by the documented test workflow (currently reports the expected skip when the B4 fixture is absent).
- No `gemini-extension/icons/` directory exists yet.

The two `__pycache__/*.pyc` files were generated by the F0 `py_compile` baseline, are ignored transient artifacts, and are not project source or cleanup candidates.

## F1 gate

Inventory completed. No code change is included in F1. Next phase may remove obsolete UI pieces only in small, dependency-checked groups, with the per-step syntax/test/reference-search gate in `LUNA_FRONTEND_REDESIGN_PLAN.md`.
