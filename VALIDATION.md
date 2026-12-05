# Validation

Executed on the local macOS host with Python 3.15.2:

`python3 -m unittest discover -s tests -v` — 20 tests passed.

Coverage includes an independently implemented brute-force oracle over 35 generated small cases, deterministic scheduling, priority ordering, skill and dependency blockers, cycles, non-preemptive windows, delivery-before-consumption ordering, stock conservation, directed/unknown travel, an intermediate job that bridges a missing direct route, bounded-search reporting, invalid inputs, HTTP endpoints and the static-file allowlist.

Browser validation is recorded separately in the collection validation record. Linux execution and real workshop workflows have not been verified. All examples are synthetic. These tests validate this documented discrete model, not real scheduling completeness outside its assumptions.
