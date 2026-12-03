# Claude — start here

You are working on **Gemini Connector** in `<workspace>`.

Read, in this order:

1. `AGENTS.md` — hard rules (claim files, no destructive git, small diffs).
2. `PLAN.md` — architecture, decisions, task board.
3. `COORDINATION.md` — who currently owns which files.
4. `STATUS.md` — latest progress and blockers.

Your tasks arrive as briefs in `handoff/`. Keep each session short (~10 messages).
If you run out of quota or context: stop, update `STATUS.md`, and leave a handoff
note so the next account can continue. All state must live on disk, never only in
this chat.

Do not edit a file that `COORDINATION.md` lists as owned by another agent.
Do not run `git reset`, `git checkout -- .`, `git clean`, or `git stash`.
