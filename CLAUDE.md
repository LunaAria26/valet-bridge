# Claude — start here

You are working on **Valet Bridge** in `<workspace>`.

Read, in this order:

1. `AGENTS.md` — hard rules (claim files, no destructive git, small diffs).
2. `PLAN.md` — architecture, decisions, task board.
3. `COORDINATION.md` — who currently owns which files.
4. `STATUS.md` — latest progress and blockers.

Task briefs may be supplied directly by the user. Historical handoff briefs are
not kept in the public source tree. Keep each session short (~10 messages). If
you run out of quota or context: stop and update `STATUS.md` with a concise
resume note. All durable state must live in the repository, not only in chat.

Do not edit a file that `COORDINATION.md` lists as owned by another agent.
Do not run `git reset`, `git checkout -- .`, `git clean`, or `git stash`.
