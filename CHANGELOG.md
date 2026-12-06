# Changelog

All notable changes to Valet Bridge. This project follows
[Semantic Versioning](https://semver.org/) once a public release exists.

## [0.1.1] — 2026-12-06

### Added

- Add a configurable user persona in the extension popup. A custom persona
  replaces the default voice for new chats, is limited to 1,200 characters, and
  is sanitized before prompt injection.

### Fixed

- Keep replies aligned with the user's latest language and require Valet Bridge
  commands for workspace file changes.
- Improve VS Code workspace discovery and keep Start available when workspace
  status is unverified.
- Bound bridge event-stream memory and progress rates, resume SSE by event ID,
  and close WebSocket clients before stopping MCP servers.
- Update persona and language anchors after tool results.

### Changed

- Use English labels and status messages in the popup's custom persona editor.
- Document install, persona, and troubleshooting steps in Indonesian and
  English inside `README.md`.

## Unreleased

### Packaging and distribution

- Rename the unpacked browser extension directory to `valet-extension/` and pin
  its ID so the Windows package can use the bridge's extension-origin allowlist.
- Add a self-contained Windows ZIP build with bundled VS Code and Word MCP
  executables, plus Windows CI and tag-triggered release publishing.
- Simplify the main installation guide in Indonesian.
- Add model-selection tips for Gemini for Education research and drafting.

### Security

- Workspace mutation tools now reject paths inside `.git`, including paths
  whose `.git` segment uses different letter casing.
- Workspace searches and file enumeration skip symlinked files and
  directories, preventing reads outside the selected workspace.
- The progress HTTP server now requires a loopback Host header on its configured
  port and only reflects explicitly allowed origins in CORS responses.
- Client progress frames now use a fixed event allowlist, reserved sequence/time
  fields, and a bounded payload size.
- File deletion and moves now act on a final symlink itself instead of its
  target; deletion protects `.git` path segments without case sensitivity.
- MCP subprocesses continue to inherit the bridge environment; filtering is
  deferred pending an owner-approved compatibility policy.
- `run_project_script` documentation now clarifies that its name allowlist does
  not sandbox project-defined `package.json` commands.
- Documented the remaining race between workspace path validation and the
  subsequent filesystem operation.
- Workspace-launched subprocesses now receive `DEVNULL` for stdin instead of
  inheriting the MCP protocol stream.
- The VS Code MCP stdio loop now logs per-request exceptions, sends a JSON-RPC
  error where possible, and continues to the next request.
- The VS Code MCP server now configures stdin, stdout, and stderr as UTF-8;
  file and subprocess text paths already specify UTF-8 explicitly.
- MCP stdout now ignores malformed/non-object messages and server-initiated
  requests instead of treating them as responses to pending calls.
- MCP stdout reader shutdown now fails all pending requests even when the child
  process has already exited.
- MCP server start/stop operations now share a lifecycle lock, and unexpected
  startup exceptions clean up the spawned child.
- Server restart and monitor recovery now share a bridge-level lifecycle lock;
  restart failures are reported while connected clients still receive status.
- Monitor iterations now log and recover from catalog/health/broadcast errors;
  status broadcasts have a finite timeout.
- Bridge shutdown now bounds stream/WebSocket cleanup and attempts MCP child
  shutdown even if an earlier teardown step fails.
- MCP stdin writes now bound `drain()` waits so a full/stalled pipe cannot hold
  the per-server write lock forever.
- MCP request timeouts/disconnects now send `notifications/cancelled`; timed-out
  Windows workspace commands attempt to terminate their full process tree.
- VS Code workspace discovery now caches a recently valid root briefly, retries
  transient misses, warns about invalid workspace environment paths, and matches
  Windows editor process names exactly.
- MCP `tools/list` now logs why workspace tools are hidden when no active
  project folder can be detected; bridge health remains available.
- Unknown MCP notifications are ignored instead of receiving an invalid
  method-not-found response with a null ID.
- MCP stderr-reader failures are now reported and mark the server unhealthy so
  the bridge can recover it.
- MCP stdout is now framed incrementally; oversized responses no longer consume
  the next frame or fail every pending request.
- `read_file_lines` now reads directly from disk beyond `read_file`'s character
  cap; truncated outlines include an explicit warning.
- Workspace subprocess output now labels and includes both stdout and stderr,
  including on nonzero exits.
- MCP tool dispatch now validates required parameters and JSON-schema types
  before calling workspace operations.
- Replay caching now applies only to tools explicitly marked read-only and is
  scoped by the resolved MCP server; rejected calls no longer clear valid cache.
- Duplicate MCP tool names now report an ambiguity error with server-selection
  guidance instead of appearing unavailable.
- Bridge tool-call timeouts now reject booleans and non-finite/non-positive
  values; the maximum bridge deadline has a margin over 300-second scripts.
- Progress busy-state tracking now uses unique per-client keys, preventing
  concurrent calls with matching request IDs from overwriting each other.
- MCP tool results now normalize non-object values into text content blocks and
  report malformed content arrays explicitly.
- Tool execution status is now finalized independently of websocket result
  delivery, and offline MCP calls no longer surface stale startup errors.
- WebSocket request tasks are now bounded per connection; fire-and-forget
  progress frames are handled inline and never receive error replies.
- `apply_patch` now documents that edits match sequentially against prior
  results and that a failed edit leaves the file unchanged.
- Workspace text writes and edits now use a same-directory temporary file and
  atomic replacement, preserving existing mode bits and line endings.
- `move_file` supports case-only Windows renames; `read_files` returns partial
  results after per-file errors and limits combined content to 1,000,000
  characters.
- Workspace searches now skip binary, unreadable, and files over 2 MiB with a
  warning summary; tree listings label symlinks without traversing them, and
  include `dist`/`build` directories.
- Test execution now falls back to pytest/.NET when a package has no test
  script; project manifests are discovered recursively, and workspace info
  accurately describes its Git-repository boolean.
- `edit_file` errors now suggest likely line-ending or whitespace mismatches
  when the requested exact text is absent.
- Bridge logs now rotate at 5 MiB with three backups, and WebSocket bind
  fallback logs the initial failure before retrying.

## [0.1.0] — 2026-12-04

First Gemini-only release. The project includes code distributed under
GPL-3.0-or-later; applicable copyright and license notices are retained.

### Added

- Gemini Connector bar anchored above the composer inside `#zs-root`, with
  hardened z-index and `pointer-events`, replacing the old in-composer mount.
- Native Gemini model picker entry; no separate provider list.
- Tool chips with name, short arguments, state, duration, and expandable output.
- Bridge diagnostics: `/status` now reports active clients, the last tool call,
  and a bounded last-error summary.
- `vscode_mcp` additions: `get_bridge_health` and `find_references`.
- Automated suite: static guard, DOM-free parser edge cases, provider fixture
  assertions (synthetic + sanitized live capture), headless Chrome layout test,
  and Python bridge/MCP tests.
- Docs: `docs/TESTING.md` checklist and fixture-capture procedure, `README.md`
  install/troubleshooting, `STATUS.md` evidence log.

### Fixed

- **Start sent nothing** (`start.noToolCall {kind:"empty"}`): the agent cover
  CSS hid every `[data-placeholder]` element, which matched Gemini's
  `.ql-editor`. A hidden editor cannot take focus, so `execCommand("insertText")`
  returned `false`, nothing was typed, and the old "composer cleared ⇒ sent"
  check waited out the timeout. The rule is now scoped to
  `:not([contenteditable]):not(.ql-editor)` and hides only the placeholder
  pseudo-element.
- Send control drift: Gemini moved the submit control from `gem-icon-button`
  to a nested `button`; the provider now resolves it by icon, then localized
  label (`Kirim pesan`), and verifies the inserted length before clicking.
- Removed the "last enabled composer control" send fallback, which could press
  the microphone/Dictation button.
- Raw JSON commands are masked from the transcript (`zs-cmd-mask`), including
  the fence-less `JSON{"command":…}` form Gemini renders in a `code-block`.

### Verified

- Live, committed build, Chrome (Indonesian UI): Start → bootstrap →
  `list_commands` (30 tools) → read-only `get_workspace_info` round trip →
  Stop mid-generation → composer usable → page reload without re-running
  historical commands.
- `npm test` passes; `/status` reports version 3.9.14 with the new fields.

### Known limitations

- Thinking turns: Gemini exposes reasoning in `<thinking-overlay>` outside
  `message-content`, which the connector never reads, so reasoning is excluded
  structurally. The legacy `model-thoughts` selector is inert on current builds.
- Windows binaries are prebuilt; other platforms run `bridge.py`.
- `run_command` is unrestricted and uses `cmd.exe /c` on Windows, so shell
  metacharacters are interpreted. It is not limited by the
  `run_project_script` script-name list.
