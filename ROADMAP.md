# Further development

- Add an independent interval-based solver and compare results on generated small cases before expanding the job limit.
- Add locked assignments, rescheduling penalties and a comparison view explaining the change from an accepted plan.
- Model depot starts, travel availability and route uncertainty explicitly instead of treating travel as a gap between work intervals.
- Support jobs that require multiple crews, staged materials and split tasks without weakening feasibility checks.
- Add a validated form editor and a draggable timeline that reruns feasibility before accepting a move.
- Add versioned local project saves and explicit schema migration; currently only exported JSON preserves input.
- Extract small blocker sets when a job cannot fit; current explanations are intentionally conservative.
- Test packaged sources on Linux Python 3.12 and add larger generated instances with recorded search budgets.
