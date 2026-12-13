# Parallel builds and git rules for AI agents

Adopted Dec 12 2026, after the first parallel build (real SF/NYC prices: Codex vs Claude Code; [decision record](../report/decisions/2026-12-12_real_prices_build.md)). Binding for every agent in this repo: Claude Code, Codex, Ian's agents and any other.

## 1. Git rules (all agents, always)

The repo is public, and branches can hold evidence we may need to go back to. Git is therefore **read-only for agents**, except for the one coordinating session described below.

**Always allowed (read-only):** `git status`, `git diff`, `git log`, `git show`, `git rev-parse`, `git ls-files`, `git branch --show-current`, `git blame`.

**Never, unless Jhon says yes to that specific action in the current session:**

| Command | Why it is dangerous here |
|---|---|
| `git add`, `git commit` | stages or records work Jhon has not reviewed |
| `git push` (a **separate** yes from the commit) | publishes to the public repo |
| `git merge`, `git rebase`, `git cherry-pick`, `git pull` | mixes builds and can hide where a change came from |
| `git reset`, `git restore`, `git checkout -- <file>`, `git clean` | can delete uncommitted work, including someone else's |
| `git checkout <branch>`, `git switch` | moves a working tree away from the branch it belongs to |
| `git stash` (any form) | **the stash is shared by every worktree**: one agent's pop can take another's work |
| `git branch` (create, delete, rename), `git tag`, `git worktree` | changes the structure the evidence lives in |
| `git config`, `git remote`, `git gc`, `git prune` | changes the repo itself |

**Never, even with a yes:** force-push; rewrite history that has been pushed; delete a branch that holds evidence (for example `prices-claude`); commit `chatgpt/`, `private/` or personal details; add AI attribution lines (Co-Authored-By, "Generated with").

**Who may do git writes:** only the coordinating session (Claude Code in the main checkout), and only after Jhon's yes: commits after a review of the staged diff, pushes after a separate yes.

## 2. When to use a parallel build

When a task is important enough that two independent agents should each build it, so that Jhon can compare and pick one. Agreement between two independent builds is itself evidence for the project. Different from the R/Python rule (BRIEF §4): there both versions are kept and compared for good; here one version is chosen and the other is kept only as evidence.

## 3. The steps

| # | Step | Who | Done when |
|---|---|---|---|
| 1 | Write one brief from the template in §5. Save it in `report/decisions/<date>_<task>_brief.md` before launching. | Coordinator + Jhon | brief saved |
| 2 | Commit or set aside everything open in the main checkout, so both builds start from one known commit. | Coordinator (with Jhon's yes) | `git status` clean except the local-only files |
| 3 | Create one worktree and branch per agent from that commit: `../CompSci II - worktrees/<task>-<agent>` on branch `<task>-<agent>`. Copy `AGENTS.md` and `CLAUDE.md` in (they are local-only). | Coordinator | `git worktree list` shows both |
| 4 | **Check the Codex usage limit first** (it is separate from the ChatGPT chat limit; the Dec 12 deck build failed twice on it). Then launch the agents with the **same brief**. Codex: `codex exec -m <model> -c 'model_reasoning_effort="<level>"' -s workspace-write -C <worktree>` with stdin from `/dev/null` and no network unless the task needs it. Note the start and end time of each. | Coordinator | both finished |
| 5 | **While they run:** no other agent session edits shared files in the main checkout (`report/process_log.csv`, `report/SESSION_HANDOFF.md`, `CLAUDE.md`, `AGENTS.md`). | everyone | — |
| 6 | **Audit.** Search each agent's command log for paths outside its worktree, for `private/` and `chatgpt/`, and for any git command from the "never" list. Write the result in the decision record. | Coordinator | audit written |
| 7 | **Compare** on the fixed criteria in §4, with facts that can be checked. If the coordinator built one of the versions, say so in the record. | Coordinator | comparison written |
| 8 | **Decide.** | **Jhon** | decision stated |
| 9 | **Record:** `report/decisions/<date>_<task>.md` (setup, audit, comparison, decision, reason, what was carried over, where the evidence is), plus one process-log row per build and one for the decision. | Coordinator | files written |
| 10 | **Keep the evidence:** commit each branch **exactly as delivered** (first commit), then any changes carried over as a **separate** commit on the chosen branch. The chosen branch goes into `main` (fast-forward, or one pull request if Jhon prefers). The other branch is **never merged and never deleted**. Push the branches only with Jhon's yes. | Coordinator (with Jhon's yes) | branches committed |
| 11 | Remove the worktrees only after both branches are committed (and pushed, if Jhon wants them on GitHub). | Coordinator | `git worktree list` clean |

## 4. Comparison criteria (always the same)

1. **Correctness:** do all tests pass, and do the two builds give the same numbers? Compare every output number.
2. **Can the tests fail?** Look for a red → green trail, or run a mutation check: break the code on purpose in a scratch copy and see whether the tests catch it.
3. **Reproducibility:** identical outputs when rerun, and ideally rebuilt from raw data.
4. **Provenance:** input hashes, code hashes, a failing exit status when a check fails.
5. **Problems found** in the spec or the data, and economic points that matter for the slides.
6. **Mistakes:** the agent's own, caught and missed.
7. **Simplicity:** code that Jhon and Ian can explain in the defense; footprint in the repo.
8. **Rules kept:** separation, git, logging, no invented numbers.

## 5. Brief template (paste, fill in the angle brackets)

```markdown
# Task: <title> (parallel build, <date>)

You are one of two agents building this task independently. Jhon compares the builds and picks one. Do your best work; there is no prize for speed.

## Your place
- Your working directory is your own git worktree on branch `<branch>`. Work only inside it.
- Do not read, list or search anything outside it: not the other worktree, not the main checkout, not `private/` or `chatgpt/`. Your command log is audited for this afterwards.
- Git is read-only for you: `status`, `diff`, `log`, `show`, `rev-parse`, `ls-files` only. Never `add`, `commit`, `push`, `merge`, `rebase`, `reset`, `restore`, `checkout`, `switch`, `stash`, `branch`, `worktree`, `clean`. (See project/PARALLEL_BUILDS.md §1. The stash is shared with the other build.)
- Scratch work (copies, probes, temporary logs) goes in `.agent-scratch/` at the root of your worktree (it is gitignored). Evidence you want kept goes in `<evidence folder>`.
- Do not edit `report/process_log.csv`, `report/SESSION_HANDOFF.md`, `CLAUDE.md` or `AGENTS.md`.

## Read first
<files>

## Goal
<one paragraph>

## What to build
<numbered list>

## Tests (write them before the code)
<list, with hand-worked expected values>
Keep the log of the tests failing before the code exists (red) and passing after (green).

## Run
<what to run, settings>

## Deliver
- Code and tests in your worktree; results in `<results folder>`.
- `<REPORT>.md` at the root of your worktree with: what changed, file by file; test results, with every failure and its fix; a results table; anything surprising; spec questions (list them, do not resolve them); your own mistakes caught.
- Your log row in `report/process_log_<agent>.csv` (create it if missing), with the columns of `report/process_log.csv`, ids `<agent letter>1, <agent letter>2, …`, and the real start and end times from `date` (leave blank if not recorded).
- Every number in the report must come from a file you produced. Never invent or estimate a number.

## If something is unclear
You cannot ask during the run. Follow the frozen spec, write the question in the report under "Spec questions", and carry on. Never change the spec yourself.

## Tools
<interpreters, packages, commands>
```

## 6. What changed from the first brief (Dec 12), and why

| Problem in the first brief | Fix in the template |
|---|---|
| Both agents were told to add the "next id" to `report/process_log.csv`, so both wrote L58 | each agent logs to its own `process_log_<agent>.csv`; the coordinator merges the chosen rows |
| "Do not open other worktrees" was a request only (the sandbox blocks writes, not reads) | the agent is told its log is audited; the audit is step 6 |
| Git limits were vague ("do not touch other branches") | explicit read-only list and "never" list; the shared stash is named |
| Scratch files landed in tracked folders (`.price-check/`) | `.agent-scratch/` is gitignored |
| No rule for shared files in the main checkout during a build (a Codex session edited `process_log.csv` and `SESSION_HANDOFF.md` at 15:37) | step 5 |
| No instruction for unclear spec points in non-interactive runs | "If something is unclear" section |
| No rule for keeping the losing build | step 10: committed as delivered, never merged or deleted |
