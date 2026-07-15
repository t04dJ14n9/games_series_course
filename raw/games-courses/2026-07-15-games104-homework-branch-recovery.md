# GAMES104 official homework-branch recovery

- Source: https://github.com/BoomingTech/Piccolo.git
- Collected: 2026-07-15
- Published: 2022-04-22 through 2022-06-03, based on the pinned upstream commit timestamps below

The first GAMES104 recovery retained the official `games104/homework04-tool-chains`
tree because the course-era cutoff selected commit
`214542257eeda28b09495fe38910d42fa2ba48b4`. While preparing the assignment
oracles, `git ls-remote` showed that the upstream repository publishes a distinct
starter branch for every programming assignment. The PA01, PA02, and PA03 trees
below are therefore preserved as separate immutable source snapshots rather than
being reconstructed from the PA04 tree.

Each directory was produced with `git archive` from the named remote ref. Nested
Git metadata was not copied. `SHA-256` is the same deterministic, mode-aware tree
hash used by `tools/acquire_games_assignments.py`; `Git tree` is the upstream Git
tree object ID.

| Assignment | Remote ref | Commit and publication timestamp | Local snapshot | Logical bytes | Files | SHA-256 | Git tree |
|---|---|---|---|---:|---:|---|---|
| PA01 | `games104/homework01-build` | `ffa910856f9f9869d1d02bde7f22362d8a50b312`, 2022-04-22T10:32:11+08:00 | `raw/games-courses/assets/games104/repositories/Piccolo-homework01-build` | 482,370,204 | 2,881 | `30ad6104fd65480e279942075caf06ad236c3a636fc0af2c3ade94221ca23c29` | `bedc46e650caf404eedd3cc45e01605a67fe4251` |
| PA02 | `games104/homework02-rendering` | `381c55486ccec3c50e1adca6cdeb08405fc2d816`, 2022-04-29T12:09:04-07:00 | `raw/games-courses/assets/games104/repositories/Piccolo-homework02-rendering` | 482,610,414 | 2,908 | `6b89a88a43be019bd795c87bf65c2db0be028ce1eb430b9ac65930b47b9d9501` | `d977889aa5d945b5e20d6f0a37b3cdd5bf3ed3b2` |
| PA03 | `games104/homework03-animation-physics` | `b46af1a2b998b5976063b7a6b091cdd1bb62ccca`, 2022-06-03T23:43:18+08:00 | `raw/games-courses/assets/games104/repositories/Piccolo-homework03-animation-physics` | 497,780,445 | 3,695 | `11a8f99fd5e71929f0f25119b74bf14b3cd8a6075921d076ff58abc1b6acd22c` | `c315e102a362e9d035837d11e45932600d7a8b6e` |

Validation performed on 2026-07-15:

- `git ls-remote --heads --tags` resolved all four official GAMES104 refs and the
  exact commits recorded here.
- Every snapshot contains the top-level Piccolo build files and engine tree.
- PA02 contains the intentionally unfinished `color_grading.frag` entry point.
- PA03 contains the intentionally unfinished animation FSM, pose blending, and
  character-controller entry points named by the official PDF.
- No `.git` directory or `.gitmodules` file remains inside any snapshot.
- The three logical sizes and deterministic hashes above were recomputed after
  extraction.

The existing PA04 snapshot and commit remain documented in
`raw/games-courses/2026-07-15-games-assignment-source-recovery.md`.
