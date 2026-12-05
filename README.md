# FieldPlan

An offline installation planning studio for fictional workshop crews. Place jobs into a half-hour schedule while accounting for crew skills, availability, prerequisites, directed travel and timed material deliveries. The browser shows a crew board, unscheduled work and a material ledger.

## Run

Requires Python 3.12+; standard library only. No package installation, account or network connection is needed.

```sh
python3 -m unittest discover -s tests -v
python3 server.py
```

Open http://localhost:4417. Override the port with `PORT=4500 python3 server.py` on Unix. The server binds to loopback. Stop it with Ctrl-C. The browser offers scenario selection, editable JSON, input import/export and result export. Editing input invalidates the result. No input is persisted by the server; save the input before closing the page.

## Model

A slot is 30 minutes. All time ranges are half-open `[start,end)`. Each job uses one crew continuously, needs every listed skill and consumes its materials at its start. A delivery at the same time is available before consumption. Stock never becomes negative. Prerequisites must finish before a dependent job starts; missing or cyclic prerequisites are rejected.

Travel is directed between consecutive jobs assigned to the same crew. Travel consumes available time between jobs, but not material. A missing inter-location route is unknown and blocks that transition. Same-location travel is zero. There is no commute to or from a depot. Crew availability windows constrain work; travel can occur outside those windows. This is a deliberate simplification.

The bounded exhaustive search assigns jobs in deterministic topological order. It considers every crew/start combination plus leaving the job unscheduled. The objective is lexicographic: maximize total priority, maximize scheduled count, minimize sum of finish slots, then choose a stable lexical tie break. All priorities are positive. `optimal` means the search exhausted the finite model, including the possibility that some jobs remain unscheduled. `feasible_limit` means the node budget was reached. Even the empty schedule is feasible; this system does not label an empty result globally infeasible.

Partial assignments relax travel constraints because a later-inserted job can bridge an otherwise unknown or too-long route. Every saved incumbent is checked against the full travel model. This avoids falsely certifying an incomplete search as optimal.

Bounds: 12 jobs, 6 crews, 96 slots, at most 100,000 search nodes. The default example uses 12,000 nodes. Increasing the budget may find a better plan but may take longer. Unscheduled explanations state directly checkable blockers or a general competition explanation, not a minimal unsatisfiable proof.

## Input and output

`presets.py` contains four original synthetic examples. Inputs are also available from `GET /api/presets`. `POST /api/solve` accepts a plan object up to 100,000 bytes. `GET /api/health` identifies the service. Outputs include assignments, objective, search status, unassigned reasons, stock ledger, remaining stock and travel slots.

The browser does not contact external services. It neither books real crews nor sends work orders. It has no multi-user persistence or integration with enterprise scheduling systems. See ROADMAP.md for extensions.

## Convenience launchers

From this directory, `./run.sh` starts this project and `./test.sh` runs its native test suite. These scripts change to their own directory, so they also work when invoked by absolute path.

## License

MIT. See `LICENSE`.
