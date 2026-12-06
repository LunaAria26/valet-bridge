# Gemini Connector — Historical Bootstrap Plan (Multi-Agent)

> This is the original 2026-12-03 bootstrap plan and is retained for project
> history. It predates the Valet Bridge rebrand, Word MCP support, and current
> audit work. Use `README.md`, `CHANGELOG.md`, and the newest `STATUS.md` entry
> for current product and release information; old TODO tables below are not a
> live task board.

| Field | Value |
|---|---|
| Project | Gemini-only browser extension and local MCP bridge |
| Workspace | `<workspace>` |
| Plan owner | OpenCode / DeepSeek V4.1 Flash ("OpenCode") |
| Other agents | **Luna** (the user's single project agent in VS Code), **Claude** (free tier, 5 rotating accounts) |
| Status | PLANNING — no code written yet |
| Version target | `0.1.1` |
| License | GPL-3.0-or-later; retain applicable upstream notices |
| Last updated | 2026-12-06 |

---

## 0. TL;DR

Build a **Gemini-only** browser extension that turns the
`gemini.google.com` web chat into an agent that can run **VS Code MCP** tools
(read/write files, search, run commands) through a **local bridge**.

The existing source already had a Gemini provider, but on Gemini the in-page
bar renders ("Ready.") and **cannot be clicked at all**. The most likely cause is
that the bar is injected **inside Gemini's Angular-managed composer subtree** and
is re-inserted every animation frame, so clicks never land. The fix is to mount
the bar in **anchored mode** (kept in our own `#zs-root`, fixed above the
composer) instead of as a child of Gemini's `<fieldset>`.

The project is built by **three agents working in one folder**, so this plan also
defines ownership, ports, a claim/lock protocol, handoff briefs, and test gates.

---

## 1. Goal and scope

### In scope
- Browser extension (Manifest V3) for `https://gemini.google.com/*` only.
- Local bridge (Python) that speaks the connector WebSocket protocol.
- Local MCP server: **`vscode_mcp`** only (28 workspace tools).
- Working loop: Start → system prompt sent into Gemini → Gemini emits a command →
  extension parses it → bridge runs the MCP tool → result is pasted back into
  the chat → Gemini continues → Stop.
- Robust in-page bar that is actually clickable on Gemini.
- Generic MCP prompt (no Roblox/Luau/Studio instructions).
- Multi-agent collaboration files and workflow.

### Out of scope (v0.1.0)
- Other AI providers (ChatGPT, Claude, DeepSeek, Kimi, Qwen, GLM, Arena, Meta,
  Grok, Mistral, Ptero).
- Roblox Studio / FigCraft / EffectCraft / Blender / Word targets.
- Standalone Electron application.
- Remote commands, skills marketplace, antislop rules, image input.
- Firefox support (Chromium only for v0.1; revisit later).
- Automated login / bypassing Google auth or bot checks.

### Non-goals
- No modification of the original `<original-reference-repo>` tree.
- No API keys. The connector drives the normal Gemini web UI.

---

## 2. Current state and diagnosis

### What works
- The existing bridge + `vscode_mcp` works in this environment. Bridge log shows
  successful `list_dir`, `read_file_lines`, `search_files`, `edit_file` calls
  (2026-12-02).
- The Gemini provider loads: the `⚠ unstable` pill is visible, which only renders
  when `P.unstableWarning` exists (`gemini.js`).
- The bar status reads **"Ready."**, which means `bridgeOk`, target `vscode`, and
  `workspaceReady` are all true (`core/main.js` `renderBar`).

### What fails
- **Nothing in the bar responds to clicks.** Start, target dropdown, ⋯ menu,
  Discord, hide — all dead. Status still says "Ready.".

### Root-cause hypothesis (high confidence)
`source-extension/providers/gemini.js` → `barMount()` returns:

```js
{ parent: <fieldset.input-area-container>, before: <input-area-v2> }
```

`core/main.js` → `placeBar()` then does `mount.parent.insertBefore(bar, mount.before)`
and marks the bar `.zs-bar-inline` (`position: static`). Consequences:

1. The bar leaves `#zs-root` (`position: fixed; z-index: 2147483600`), so it can be
   covered by `.cdk-overlay-container { z-index: 2147483646 !important }`
   (`overlay.css:900`) or by Gemini's own composer layers.
2. `placeBar()` runs **every animation frame** and re-inserts the bar whenever the
   next sibling differs. Angular can insert/replace nodes in the composer; each
   move detaches the element between `mousedown` and `mouseup`, so **the browser
   never fires a click** on it.
3. If an ancestor is `inert` or `pointer-events: none`, no CSS on the bar can fix
   it — the whole subtree is dead.

### Fix direction
- Replace Gemini's `barMount()` with `barAnchor()` so the core uses **anchored
  mode**: the bar stays in `#zs-root`, `position: fixed`, above the composer, and
  Gemini's composer gets reserved `padding-top`.
- Harden `z-index` against `.cdk-overlay-container`.
- Verify with the DevTools snippet in §11.1 before/after.

### Existing code hot spots
- `source-extension/providers/gemini.js` — selectors, `barMount`, send/read logic.
- `source-extension/core/main.js` — `renderBar` (~4165), `placeBar` (~4703),
  `barMount` (~4659), `startSession` (~2500), prompt injection (~2324).
- `source-extension/core/config.js` — `buildSystemPrompt` (~168), Roblox-heavy.
- `source-extension/background.js` — `PORT = 17613` (~23), `PROVIDER_URLS` (~30).
- `source-extension/manifest.json` — providers + CSP `17613`.
- `bridge.py` — `PORT` (~33), `STREAM_PORT` (~37).
- `start.bat` — kills PID on `17613` (~39), runs `bridge.exe` (~56).
- `config.json` — currently one `vscode` server pointing at `vscode_mcp.exe`.

---

## 3. Architecture

```
┌──────────────┐   reads reply   ┌────────────────────────┐   WebSocket    ┌────────────┐   stdio/MCP   ┌──────────────┐
│ Gemini web   │ ──────────────▶ │ Gemini Connector ext.  │ ─────────────▶ │  bridge.py │ ────────────▶ │  vscode_mcp  │
│ gemini.      │ ◀────────────── │ content + background   │ ◀───────────── │  :18613    │ ◀──────────── │  workspace   │
│ google.com   │  pastes result  │ (#zs-root UI)          │                │            │               │              │
└──────────────┘                 └────────────────────────┘                └────────────┘               └──────────────┘
```

Command format (one per reply, inside a fenced code block):

```json
{"command": "read_file", "params": {"path": "src/app.js"}}
```

The extension:
1. Detects the newest `<model-response>` turn.
2. Extracts the non-thinking reply text from `<message-content>`.
3. Parses the command with `core/parser.js`.
4. Calls `background.js` → bridge → MCP server.
5. Pastes `Output of 'name': ...` back into the Gemini composer and sends it.

---

## 4. Key decisions (ADR summary)

| # | Decision | Rationale |
|---|---|---|
| D1 | Adapt an existing connector instead of writing from scratch | Proven bridge, parser, loop, and MCP server. Fastest path. |
| D2 | Keep only the `vscode` MCP target | User only needs VS Code workspace access. Less config surface. |
| D3 | **Dedicated port `18613` / stream `18614`** | Another local bridge uses `17613/17614`; separate ports prevent launcher conflicts. |
| D4 | **Anchored bar mode** on Gemini (no node injection into Angular) | Fixes the unclickable bar and survives Angular re-renders. |
| D5 | Keep `#zs-root` and all our UI outside the site's framework subtree | Prevents the site from re-rendering/moving our controls. |
| D6 | Keep the Gemini connector isolated from other local bridges | Independent configs, ports, and folders avoid collisions. |
| D7 | Prevent double injection on `gemini.google.com` | Another extension may also inject on Gemini. Use Chrome site-access settings (see §6.2) or a separate browser profile. |
| D8 | Rewrite the system prompt for generic MCP/VS Code | Current prompt is Roblox/Luau-specific and confuses Gemini. Shorter, explicit prompt = fewer dropped tool calls. |
| D9 | Single working tree, single branch, claim-before-edit | Worktrees/branches would hide files from Claude's MCP workspace view. Coordination happens in files, not branches. |
| D10 | All state lives on disk (`PLAN.md`, `COORDINATION.md`, `STATUS.md`) | Claude has 5 accounts; a new account must resume with zero chat memory. |
| D11 | Keep GPL-3.0 and applicable attribution notices | Required notices for included upstream code remain intact. |

---

## 5. Repository layout (target)

```
<workspace>\
├── PLAN.md                     # copy of this master plan (single source of truth)
├── AGENTS.md                   # rules every agent must follow
├── COORDINATION.md             # live task claims / locks / handoffs
├── STATUS.md                   # append-only work log
├── CLAUDE.md                   # short pointer: "read AGENTS.md + PLAN.md"
├── .github/
│   └── copilot-instructions.md # short pointer for VS Code Copilot/Luna
├── gemini-extension/           # load unpacked (Chromium)
│   ├── manifest.json           # gemini only, port 18613 in CSP
│   ├── background.js           # PORT = 18613, PROVIDER_URLS = gemini only
│   ├── overlay.css             # branding + z-index hardening
│   ├── popup.html / popup.js   # Gemini only, bridge 18613
│   ├── icon.png
│   ├── core/
│   │   ├── config.js           # NEW generic VS Code MCP prompt
│   │   ├── parser.js
│   │   ├── guard.js
│   │   └── main.js
│   └── providers/
│       └── gemini.js           # barAnchor, updated selectors
├── bridge.py                   # PORT default 18613, STREAM_PORT 18614
├── vscode_mcp.py               # unchanged copy
├── vscode_mcp.exe              # copied for Windows convenience
├── config.json                 # only the vscode server, local paths
├── start.bat                   # "Gemini Connector Bridge", frees 18613 only
├── requirements.txt            # websockets, aiohttp
├── README.md
├── CHANGELOG.md
├── docs/
│   ├── DECISIONS.md            # ADR detail (optional; §4 is the summary)
│   └── TESTING.md              # manual browser checklist
├── handoff/
│   ├── claude-001-bar-fix.md   # example briefs for Claude
│   └── luna-001-tests.md
└── tests/
    ├── fixtures/
    │   └── gemini-2026-12.html # saved DOM snapshot (user-provided)
    ├── test_gemini_parse.js
    └── test_bridge_smoke.py
```

> Note: The upstream reference checkout stays untouched.

---

## 6. Environment, ports, and coexistence

### 6.1 Port allocation

| Service | Other local bridge | Valet Bridge |
|---|---|---|
| Bridge WebSocket | `17613` | **`18613`** |
| Live view / SSE | `17614` | **`18614`** |
| Bridge process | Separate folder | Valet Bridge folder |
| MCP server | its own `vscode_mcp.exe` | its own copy |

Rules:
- Never start the Gemini Connector on `17613/17614`.
- `start.bat` for the new project must free **only** `18613`.
- Do not `taskkill` by broad image name (`python.exe`, `bridge.exe`); target the
  PID listening on `18613` only.

### 6.2 Avoiding two extensions on Gemini

Another browser extension may also inject on `gemini.google.com`. Choose ONE:

- **Option A (recommended): Chrome site-access control.**
  `chrome://extensions` → the other extension → Details → Site access → "On specific sites"
  → keep `claude.ai` (and whatever else), **remove `gemini.google.com`**.
  Keep the other extension enabled only on the sites where it is needed.
- **Option B: separate browser profile.**
  Use separate browser profiles for different extensions.
- **Option C: temporarily disable the other extension** while testing Gemini.

Never run two extension bars on the same Gemini tab.

### 6.3 Workspace targeting

Both connectors use `vscode_mcp`, which resolves the active VS Code folder
(`ZS_WORKSPACE` / `VSCODE_WORKSPACE` env, else VS Code storage). The workspace
must be **this folder** so all agents see the same files.

Optional pin (recommended for reproducibility): set `ZS_WORKSPACE` before
starting the Gemini Connector bridge:
```
set ZS_WORKSPACE=<workspace>
```

---

## 7. Agent roles and rules

### Roles

| Agent | Strengths | Owns | Avoid |
|---|---|---|---|
| **OpenCode (DeepSeek)** | full shell + file tools, browser automation, long context | scaffolding, core/bridge/background/manifest, cross-file refactors, integration, final review | burning tokens on repeated whole-file reads |
| **Luna** | the user's single project agent in VS Code; can run terminal/tests and access the workspace | implementation, tests, review, targeted refactors, running checks, README/docs, and acceptance evidence | large architectural rewrites |
| **Claude (free, 5 accounts)** | strong reasoning/review | prompt review, selector audit, code review, small bounded fixes, docs | exploratory work, big multi-file changes, long sessions |

There is no separate User role; tasks formerly assigned to User are assigned to
Luna. If a live check needs desktop interaction unavailable in the current
session, Luna requests and records the user's observation as acceptance evidence.

### Hard rules (all agents)

1. **Claim before edit.** Before touching a file, add a row/claim in
   `COORDINATION.md`. Do not edit a file another agent has claimed.
2. **One writer per file** at a time. If you must touch a claimed file, request a
   handoff; do not race.
3. **Do not run `git reset`, `git checkout -- .`, `git clean`, or `git stash`** on
   the shared tree. Only the human or OpenCode may do destructive git operations,
   and only with an explicit request.
4. **Do not delete `.git` or `PLAN.md`.**
5. **Do not modify `<original-reference-repo>`.**
6. **Do not run broad formatters** (Prettier/ESLint --fix over the repo).
7. Keep diffs **small and scoped**; update `STATUS.md` after each task.
8. **Never commit logs, secrets, `config.json` with absolute personal paths, or
   `logs/`.**
9. **No port changes** without updating plan + manifest CSP + background + start.bat.
10. **Provider DOM changes** require either a live confirmation (user) or a saved
    fixture. No guessing selectors.
11. Claude: keep each task **≤ ~10 messages**. If context grows, stop, write a
    handoff note, and let the next account resume from files.
12. Report exactly: what changed (files + lines), what was tested, what is still
    broken.

---

## 8. Workflow and coordination protocol

### 8.1 Task lifecycle

```
TODO → CLAIMED → IN PROGRESS → REVIEW → DONE
                    │
                    └── BLOCKED (reason + who can unblock)
```

### 8.2 Claim format (in `COORDINATION.md`)

```md
| Task | Owner | Status | Files (exclusive) | Since | Notes |
|---|---|---|---|---|---|
| B2 bar anchor | OpenCode | IN PROGRESS | providers/gemini.js, overlay.css | 12-03 16:20 | testing |
```

Rules:
- Claim includes the **exact files** you will write.
- Release/close the claim when done or blocked.
- If a task needs an unclaimed file, add it to the claim first.

### 8.3 Status log format (in `STATUS.md`)

```md
## 2026-12-03 16:20 — OpenCode — B2 (DONE)
- Changed: providers/gemini.js (barMount → barAnchor), overlay.css (z-index)
- Test: user reloaded ext; Start clickable; prompt sent; command ran
- Next: C1 selector audit
- Blockers: none
```

### 8.4 Handoff briefs (for Claude / Luna)

Every delegated task gets a file in `handoff/`:

```md
# TASK <ID> — <title>
Repo: <workspace>
Read first: PLAN.md §<n>, <file>:<lines>
Goal: ...
Do NOT touch: <files>
Constraints: ...
Acceptance criteria:
- [ ] ...
Return: summary + files/lines + test output + open questions
```

The user pastes the brief path (or contents) into the agent's chat. Claude reads
files via the local `read_file` / `read_file_lines` MCP tools.

### 8.5 Review rule

No task is `DONE` until a **different agent** has reviewed the diff (or Luna
has recorded the user's acceptance of a manual test). Self-review alone is not
enough.

### 8.6 Git

- `git init` once in the workspace, `.gitignore` first.
- One branch (`main`), small commits.
- Commit message: `[task-id] short summary` + optional agent suffix.
- Only OpenCode or Luna, with explicit user approval, commits on behalf of the
  group, unless a task says otherwise.

---

## 9. Task board

> This board is the original plan and is **not** updated per task. Live status,
> claims, and evidence live in `COORDINATION.md` and `STATUS.md`.

Status values start as `TODO`. Owners are assigned when claimed.
`DEP` = must finish first.

### Phase A — Foundation (OpenCode)
| ID | Task | Owner | Files | Dep | Status |
|---|---|---|---|---|---|
| A1 | Copy plan into workspace as `PLAN.md`; create `AGENTS.md`, `COORDINATION.md`, `STATUS.md`, `CLAUDE.md`, `.github/copilot-instructions.md` | OpenCode | root docs | — | TODO |
| A2 | `git init` + `.gitignore` + initial commit of source reference | OpenCode | `.git`, `.gitignore` | A1 | TODO |
| A3 | Create the `gemini-extension/` skeleton from existing source; delete other providers/tests | OpenCode | `gemini-extension/**` | A2 | TODO |
| A4 | Manifest: Gemini only, remove other hosts/content scripts, CSP 18613 | OpenCode | `manifest.json` | A3 | TODO |
| A5 | `background.js`: `PORT=18613`, `PROVIDER_URLS` = gemini only | OpenCode | `background.js` | A4 | TODO |
| A6 | `bridge.py`: default `PORT=18613`; copy `vscode_mcp`; write `config.json` + `start.bat` + `requirements.txt` | OpenCode | bridge files | A3 | TODO |
| A7 | Branding: name "Gemini Connector", version 0.1.0, popup text, title | OpenCode | manifest, popup, overlay | A4 | TODO |

### Phase B — Gemini bar fix (Luna + OpenCode)
| ID | Task | Owner | Files | Dep | Status |
|---|---|---|---|---|---|
| B0 | Run DevTools diagnostic snippet on Gemini, paste result | Luna | — | — | TODO |
| B1 | Replace `barMount()` with `barAnchor()` in Gemini provider | OpenCode | `providers/gemini.js` | B0 | TODO |
| B2 | z-index + `pointer-events` hardening vs `.cdk-overlay-container` | OpenCode | `overlay.css` | B1 | TODO |
| B3 | Verify all bar controls clickable (Start, target, ⋯, Discord, hide) | Luna + OpenCode | — | B2 | TODO |
| B4 | Save DOM snapshot to `tests/fixtures/gemini-2026-12.html` | Luna | fixture | B3 | TODO |

### Phase C — Provider validation (OpenCode + Luna)
| ID | Task | Owner | Files | Dep | Status |
|---|---|---|---|---|---|
| C1 | Audit selectors: editor, turns, reply, thinking, action buttons, composer frame | OpenCode | `providers/gemini.js` | B4 | TODO |
| C2 | Verify send path (`execCommand` + `insertLineBreak`) and truncation | OpenCode | `providers/gemini.js` | C1 | TODO |
| C3 | Verify stop/wedge detection and turn counting | OpenCode | `providers/gemini.js` | C1 | TODO |
| C4 | Write unit tests against fixture (parse/classify/selectors) | Luna | `tests/**` | B4 | TODO |
| C5 | Review C1–C3 for regressions | Claude | — | C1–C3 | TODO |

### Phase D — Prompt rewrite (OpenCode + Claude + Luna)
| ID | Task | Owner | Files | Dep | Status |
|---|---|---|---|---|---|
| D1 | Rewrite `buildSystemPrompt` for generic VS Code MCP (no Roblox/Luau) | OpenCode | `core/config.js` | A3 | TODO |
| D2 | Review prompt for clarity, token size, ambiguity | Claude | `handoff/claude-002-prompt.md` | D1 | TODO |
| D3 | Verify prompt matches parser expectations and tool envelope | Luna | `core/config.js`, `core/parser.js` | D1 | TODO |
| D4 | Update feedback strings (`parseError`, unknown tool, etc.) | OpenCode | `core/config.js` | D1 | TODO |

### Phase E — End-to-end integration (Luna + all)
| ID | Task | Owner | Files | Dep | Status |
|---|---|---|---|---|---|
| E1 | Manual checklist run (§11.3) | Luna | — | B3, C2, D1 | TODO |
| E2 | Read bridge log, diagnose first failure | Claude | — | E1 | TODO |
| E3 | Fix loop issues found | OpenCode | scoped | E2 | TODO |
| E4 | Re-test until full loop passes | Luna + OpenCode | — | E3 | TODO |

### Phase F — Packaging and docs (Luna + OpenCode)
| ID | Task | Owner | Files | Dep | Status |
|---|---|---|---|---|---|
| F1 | README: install, ports, usage, troubleshooting | Luna | `README.md` | E4 | TODO |
| F2 | CHANGELOG + LICENSE/attribution | OpenCode | `CHANGELOG.md`, `LICENSE` | E4 | TODO |
| F3 | Optional: rebuild `vscode_mcp.exe` / bridge exe | OpenCode | build | E4 | TODO |
| F4 | Final review + tag `v0.1.1` | Luna + OpenCode | — | F1–F3 | PUBLISHED; LIVE CHECK PENDING |

---

## 10. Technical work detail

### 10.1 Skeleton copy (A3)
Copy only the required files from the upstream source:

```
source-extension/  → gemini-extension/
  core/{config,parser,guard,main}.js
  providers/gemini.js
  overlay.css, popup.html, popup.js, icon.png, manifest.json, background.js
bridge.py, vscode_mcp.py, vscode_mcp.exe, LICENSE, .gitattributes
```

Delete:
- `core/antislop-data.js` (unless the new prompt keeps antislop).
- all other `providers/*.js`.
- Standalone application, release notes, logs, and unused assets.
- setup scripts for FigCraft/EffectCraft/Word.
- existing tests that target removed providers (replace with Gemini tests).

### 10.2 Port changes (A4–A6)
- `manifest.json` CSP: replace `17613` with `18613`.
- `background.js`: `const PORT = 18613;`
- `bridge.py`: `PORT = int(os.environ.get("ZS_BRIDGE_PORT", "18613"))`; stream = `PORT + 1`.
- `start.bat`: `title Gemini Connector Bridge`; netstat `:18613`; run `bridge.exe`.
- `popup.js`: `SUPPORTED_HOSTS = ["gemini.google.com"]`; `DEFAULT_AI_URL = "https://gemini.google.com/app"`.

### 10.3 Bar anchor fix (B1)
In `providers/gemini.js`:
- Remove `barMount()`.
- Add:
```js
// Keep the bar OUT of Gemini's Angular-managed composer subtree. The core
// positions it as a fixed overlay hugging this element and reserves padding.
function barAnchor() {
  return document.querySelector(S.inputArea) || null;
}
```
- Export `barAnchor` in the provider object.
- Keep `composerFrame()` for geometry.
- Ensure `getEditor()` still excludes `#zs-root`.

In `overlay.css`:
- Make sure our anchored bar outranks Gemini portals. Either raise our z-index above
  `2147483646` (e.g. `2147483647`) or scope the `.cdk-overlay-container` lift so it
  does not cover the bar. Test both; prefer the least intrusive.
- Add `pointer-events: auto` on `#zs-bar` and `#zs-root` if not already inherited.

In `core/main.js` (only if needed):
- Ensure anchored mode is chosen when `barAnchor` exists (it already is, ~4782).
- Consider a small guard: do not re-insert the bar every frame if the parent/sibling
  is unchanged (already present at ~4756; verify it actually stabilizes).

### 10.4 Gemini selectors to re-validate (C1)
Current assumptions (from `gemini.js`):
| Purpose | Selector |
|---|---|
| user turn | `user-query` |
| assistant turn | `model-response` |
| reply text | `message-content` |
| thinking | `model-thoughts` |
| editor | `.ql-editor[contenteditable='true']` (fallback `.ql-editor`) |
| composer frame | `input-area-v2` |
| code block | `code-block` |
| send/stop/mic | `mat-icon[fonticon]` = `arrow_upward` / `stop` / `mic` |

Check against the live DOM and the saved fixture. If Gemini changed any, update the
`S` object at the top of the provider.

### 10.5 Prompt rewrite (D1)
Replace the Roblox-centric `buildSystemPrompt` with a compact prompt that states:
- You are a coding agent inside a live Gemini chat. An extension in this page reads
  your replies and executes commands on the user's machine.
- Reply with **exactly one** command per message, inside a fenced code block:
  ```json
  {"command": "tool_name", "params": {...}}
  ```
- Use exact tool names/params from `list_tools`; never invent parameters.
- After a command, wait for `Output of '...'` before continuing.
- Never use Gemini's native tools or claim you cannot run tools.
- Do not put multiple commands in one reply.
- Keep prose short; the command is the important part.
- Do not repeat the full system prompt.

Remove: `###LUA###`, `###END_LUA###`, Roblox/Studio/WaitForChild guidance, antislop
word rules, skill blocks.

Keep `SYS_MARKER` and `RESEND_MARKER` behavior (used for camouflage and re-injection).

### 10.6 Extraction of the reply
The provider already reads only non-thinking `<message-content>` text. Verify:
- tool blocks inside `<model-thoughts>` are never executed;
- fenced `code-block` commands are hidden (camouflage) but still parsed;
- command JSON survives `textContent` (Angular code block rendering).

---

## 11. Test plan and acceptance criteria

### 11.1 DevTools diagnostic (run before and after B1)
Paste in the Gemini tab console:

```js
(async () => {
  const bar = document.querySelector('#zs-bar');
  const btn = document.querySelector('#zs-action');
  if (!bar || !btn) return 'bar/start not found';
  const r = btn.getBoundingClientRect();
  const hit = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
  const chain = [];
  for (let n = hit; n && chain.length < 6; n = n.parentElement)
    chain.push(n.tagName + (n.id ? '#' + n.id : '') +
      (typeof n.className === 'string' && n.className
        ? '.' + n.className.split(/\s+/).slice(0, 3).join('.') : ''));
  let moves = 0;
  const mo = new MutationObserver(() => moves++);
  mo.observe(bar.parentElement, { childList: true });
  await new Promise((res) => setTimeout(res, 1000));
  mo.disconnect();
  return {
    state: document.querySelector('#zs-state')?.innerText,
    startDisabled: btn.disabled,
    hitElement: chain,
    hitInsideBar: !!(hit && hit.closest('#zs-bar')),
    barParent: bar.parentElement?.tagName + '.' + (bar.parentElement?.className || ''),
    barPointerEvents: getComputedStyle(bar).pointerEvents,
    parentPointerEvents: getComputedStyle(bar.parentElement).pointerEvents,
    fieldsetDisabled: bar.closest('fieldset')?.disabled ?? null,
    insideInert: !!bar.closest('[inert]'),
    domMovesIn1s: moves
  };
})()
```

Interpretation:
- `hitInsideBar: false` → something covers the bar.
- `insideInert: true` or `fieldsetDisabled: true` → ancestor kills clicks; anchoring
  out of the subtree is required.
- `domMovesIn1s > 0` → bar is being re-inserted; anchoring or a stability guard is
  required.
- `parentPointerEvents: "none"` → CSS fix alone is not enough; move the bar.

### 11.2 Automated checks
```powershell
# Python
python -m py_compile bridge.py vscode_mcp.py

# JS syntax
node --check gemini-extension/background.js
node --check gemini-extension/core/main.js
node --check gemini-extension/core/parser.js
node --check gemini-extension/core/config.js
node --check gemini-extension/providers/gemini.js
node --check gemini-extension/popup.js

# Existing tests (adapt if they reference removed providers)
python test_bridge.py
node test-parser.js
```

### 11.3 Manual end-to-end checklist
- [ ] Extension loads without errors (`chrome://extensions`).
- [ ] Popup says "Connected" and bridge version matches.
- [ ] On Gemini, bar shows "Ready."
- [ ] Start is clickable and starts a session.
- [ ] System prompt is typed and sent (visible in chat).
- [ ] Gemini replies with exactly one JSON command.
- [ ] Bridge log shows the tool call.
- [ ] VS Code reflects the change (file read/write).
- [ ] Result appears back in the chat.
- [ ] Gemini continues with the next command.
- [ ] Stop halts the loop; composer is usable again.
- [ ] Reloading the page does not leave the composer locked.
- [ ] Large tool output does not freeze Gemini (truncation works).

### 11.4 Definition of done (v0.1.0)
- All of §11.3 passes twice in a row on a fresh chat.
- No console errors from the extension.
- Only ports 18613/18614 are used.
- Other local bridges continue using their separately assigned ports.
- README explains install, ports, coexistence, and known limits.

---

## 12. Handoff templates

### 12.1 Claude brief (small task)
```md
# TASK <id> — <title>
Repo: <workspace>
Read first: PLAN.md §<n>; <file>:<start>-<end>
Context: <2-4 sentences, self-contained>
Do:
1. ...
Constraints:
- Touch only: <files>
- Do not run git reset/checkout/clean.
- Keep the reply short; one task per session.
Acceptance:
- [ ] ...
Return: summary, files+lines changed, test output, open questions.
```

### 12.2 Luna brief (VS Code task)
```md
# TASK <id> — <title>
Goal: ...
Files: ...
Run: <node/python commands>
Acceptance: ...
Update: STATUS.md row + COORDINATION.md claim.
```

### 12.3 Claude account rotation log (in `COORDINATION.md`)
```md
| Date | Account | Task | Session ended | Notes |
|---|---|---|---|---|
| 12-03 | #1 | C5 review | quota | resumed in #2 from STATUS.md |
```

---

## 13. Risks and mitigations

| Risk | Impact | Mitigation |
|---|---|---|
| Gemini DOM changes (Angular) | provider breaks | anchored bar; fixture-based tests; re-audit before release |
| Bar covered by Gemini portals | unclickable | z-index above `.cdk-overlay-container`; `elementFromPoint` test |
| Two extensions on Gemini | double bar / conflicts | site-access exclusion or separate profile (D7) |
| Bridge port collision | both connectors die | dedicated 18613/18614 (D3) |
| Concurrent edits by 3 agents | lost work | claim table, one writer per file, small commits |
| Claude free quota runs out | stalled task | small briefs, on-disk state, 5-account rotation |
| `git` destructive command by an agent | lost work | hard rule §7.3; only human/OpenCode |
| Google anti-automation / ToS | account risk | normal UI only, no stealth, user accepts risk |
| Large tool output freezes Quill | page hang | existing truncation; verify limits |
| Python missing on Windows | bridge won't start | ship `bridge.exe` or require Python 3.9+ |
| Absolute paths in `config.json` | broken on other machine | generate at start; document |

---

## 14. Glossary

- **Bridge**: local Python WebSocket server (port 18613) that runs MCP tools.
- **MCP**: Model Context Protocol; here, `vscode_mcp` exposes workspace tools.
- **Provider**: per-site JS module (`providers/gemini.js`) with selectors and I/O.
- **Core**: provider-agnostic loop/UI (`core/main.js`, `config.js`, `parser.js`).
- **Turn**: one user or assistant message element in Gemini's DOM.
- **Chip**: the small in-chat status card the extension renders for a tool call.
- **Anchored mode**: bar stays in `#zs-root` (fixed) and hugs the composer, instead
  of being inserted into the site's DOM.
- **Luna**: the user's single project agent working inside VS Code in this workspace.
- **Claude**: the free-tier Claude chat, with rotating accounts.

---

## 15. Bootstrap sequence (first 30 minutes after switching to Build)

1. Copy this file to `<workspace>\PLAN.md`.
2. Create `AGENTS.md`, `COORDINATION.md`, `STATUS.md`, `CLAUDE.md`,
   `.github/copilot-instructions.md`.
3. `git init`; add `.gitignore` (logs, config.json, node_modules, __pycache__,
   .venv, dist, build).
4. Create the skeleton (A3) and commit `[A3] skeleton`.
5. Apply port changes (A4–A6) and commit `[A4-A6] ports`.
6. Apply the bar anchor fix (B1–B2).
7. Ask the user to reload the extension and run the §11.1 snippet + click test.
8. Record the result in `STATUS.md`; proceed to selector audit (C1).

---

## 16. Plan change log

| Date | Change | By |
|---|---|---|
| 2026-12-03 | Initial plan (Gemini-only fork, bar fix, ports, multi-agent protocol) | OpenCode |
