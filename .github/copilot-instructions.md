# Copilot / Luna — repository instructions

Project: **Gemini Connector**, a Gemini-only browser extension that drives Gemini through a local MCP bridge.
Workspace: `<workspace>`.

Before doing anything, read:

1. `AGENTS.md` — hard rules.
2. `PLAN.md` — architecture and task board.
3. `COORDINATION.md` — active file claims.
4. `STATUS.md` — latest progress.

Key constraints:

- Claim a file in `COORDINATION.md` before editing it. One writer per file.
- Never run destructive git commands (`reset`, `checkout -- .`, `clean`, `stash`).
- Never modify the upstream reference checkout outside this workspace; treat it as read-only.
- Bridge port is **18613** (stream **18614**). A separate Claude bridge owns 17613/17614.
- Extension lives in `gemini-extension/`.
- Update `STATUS.md` after each task.
- Keep diffs small and scoped; report files and line ranges.
