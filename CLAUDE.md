# klipper-ui: StarStack S1 printer software

Klipper, Moonraker and Mainsail setup for the StarStack S1: printer config (`config/s1/`), the macros behind
every button (`macros/`), the Mainsail theme, `install.sh`, the update helper and the PC scripts that drive
the printer's Pi. Not here: the touchscreen code (`StarStackCo/KlipperScreen-starstack`, its own CLAUDE.md),
the PZ probe board (toolboard-pz-probe), and business facts. Prices, published specs and claims live in a
claude.ai project this repo can't see: never state one, say it needs checking there.

## Read first
Read `docs/DECISIONS.md` (decisions, questions, build/deploy log; older ones in `docs/archive/`) and
`docs/PLAN.md` before changing anything. Also source of truth: `docs/test-checklist.md`,
`docs/macro-safety-review.md`, `docs/requirements.md`, `docs/BACKLOG.md`, `README.md` (install, update,
release, scripts).

The touchscreen fork sits beside this repo (`../KlipperScreen-starstack`, D-121). Before reading or
changing anything there, read `../KlipperScreen-starstack/CLAUDE.md` first; its rules apply there (D-123).

## Workflow (from the docs)
- Work on `dev`. `main` is what printers install; it changes only by a PR from `dev` after the bench
  checklist passes (README). Debug builds go on branch `bench`, never `dev` (D-061).
- Nothing is deployed to the printer or pushed without the user's OK for that step (D-003). Stop and ask
  when anything is unclear (PLAN section 7). Least invasive layer first: theme, then macros, then code (PLAN 3).
- Reviews (yours, `/code-review`, a subagent's) follow `REVIEW.md`.
- Macro changes: `python tools/check_macros.py` (CI runs it too) and an update to the macro safety review.
- Reach the Pi over SSH only through `scripts/pi.sh` (logs to `logs/`) and show every command and reply in chat.
  Moonraker HTTP calls from this PC, as in `print-job`, go straight to port 7125, for reading status and for
  upload, queue and start only; restarts and G-code go through `pi.sh` or `deploy-cfg.sh` after the idle check.
  `scripts/ks-screenshot.sh` is the one script that runs `ssh` itself (a binary PNG can't go through `pi.sh`'s text log).
  Claude never handles passwords, keys or tokens; the user types sudo and Wi-Fi passwords (D-007, D-008).
- Skills: `printer-config` (any config, macro or tuning change), `release` (dev to stable), `branch-review` (D-136, before a merge or release), `print-job` (slice, check, upload, queue or start a print; `~/.claude/skills/print-job/` on this PC is a junction to this folder, so every chat loads this one file; D-119).
- To click through OrcaSlicer (imports, menus, screenshots, a new version), use the Claude VM, not the user's
  OrcaSlicer: `Documents\Claude\workshop-kb\facts\pc-tooling.md`, "The Claude VM". No printer contact or prints from it.

## Parallel sessions (D-133)
- A session that edits files runs in its own worktree on a branch from `dev`; only read-only sessions share
  this folder. Commit only your own changes: uncommitted files you didn't touch belong to another session.
  Make it with `git worktree add -b <name> .claude/worktrees/<name> dev`, or the worktree tool, which
  `.claude/settings.json` sets to branch from the session's HEAD: `dev` when started here, since this folder
  stays on `dev` (the tool's default is `main`, the last release; D-138).
- Inside a branch, new log entries use `D-NEW`, `Q-NEW`, `B-NEW` and `Run NEW` with a short topic. The real
  number is given when the branch merges into `dev`, one branch at a time (`python tools/check_ids.py --next D`).
- Before a branch merges into `dev` (D-136), run the `branch-review` skill and show the user the count.
- One session at a time talks to a given printer's Pi (`pi.sh`, deploys, restarts). Before using it, ask the user
  whether another session is using that Pi, and name it by hostname: `starstack-s1` or `starstack-s1-<something>`
  (`starstack-s1-prototype` for the prototype). Every printer in the house has its own hostname, so any work on one
  printer names it, and asks which one when the request doesn't say.

## Recording work
- A decision is a `D-NNN` row at the top of the Decisions table in DECISIONS.md, same columns; questions are
  `Q-NNN` rows; later work is a `B-NN` row in BACKLOG.md.
- Every deploy gets a build/deploy log row; every test gets a new Run section in test-checklist.md.

## Hazards and open defects
- Never restart Klipper or reload macros while printing: it ends the print. `scripts/pi.sh` refuses restart-type
  commands unless `print_stats.state` is idle; don't work around it (only the user sets `PI_UNCHECKED_RESTART=1`).
- Shut the Pi down before unplugging it; a hard power loss corrupted a repo on the Pi (Q-045, D-035).
- `config/s1/` is the production standard, `config/s1-proto/` the old prototypes (stress-test machines). Both
  include `config/s1_common.cfg`: shared changes go there, per-printer values in their `printer.cfg`.
  `deploy-cfg.sh` only deploys `config/<type>/` to a Pi of that printer type (D-174, D-173).
  Values marked `NEW-S1` are not measured yet: no `NOZZLE_CLEAN` or print until none remain.
- Moonraker `trusted_clients` must list every private range, never one subnet (D-102).
- Mainsail isn't pinned (B-12) and anyone on the network can control the printer (B-13).
- The old prototype's bed is about 2 mm out of level, left side high since the 11-18 rewire (mesh at 5 mm/s, paper-checked, Run 22, before the new S1 existed); tram it. The new S1's bed is not measured for this. The PZ misses the bed when the toolhead cable is tight: keep a big loop (same Run). Meshes before D-134 had false triggers: don't tram from them.
- The PZ probe triggers from vibration while moving, so it can't detect collisions (D-099).
- Power loss recovery and crash detection are design only (D-098, D-099, `docs/power-loss-recovery.md`).

## Style
American spelling (D-039). Direct, and say why. No em dashes or dash-style hyphens. Point to docs instead
of repeating them; anything long belongs in a doc or a skill.
