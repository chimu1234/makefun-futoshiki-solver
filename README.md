# Futoshiki Queue Propagation + Hidden Singles: 31 Practice Puzzles in 43 ms

[![Bounty](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)
[![Rank](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/chimu1234/makefun-futoshiki-solver/rank.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)
[![Reward](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/chimu1234/makefun-futoshiki-solver/reward.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)

Entry for the make.fun bounty [Futoshiki Blitz: Fastest Inequality Grid Solver](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989): batches of up to 32 Futoshiki puzzles (N 4-8, Latin rows and columns, givens, `<` clues) in pure Python, least CPU wins. Free entry ($0 fee, verified in the official kit), $2 across 3 places, deadline December 21, 2026, 09:00 Beijing time.

## How it works

`main.py` keeps each cell's possible values as a bitmask and propagates through a work queue:

- A cell down to one value removes that value from its row and column; each inequality `a < b` trims `a` below `b`'s largest remaining value and `b` above `a`'s smallest, so bounds travel through empty cells instead of waiting for them to fill.
- Only cells whose mask shrank are revisited (queue, not full sweeps). When the queue drains, a hidden-single scan — two bitmask ORs per row and column — assigns any value that fits in only one cell of its row or column, then propagation resumes.
- Search branches on the cell with the fewest values left (most inequality neighbours first on ties), copying the mask list per branch.

Measured on the build machine: the kit practice file (31 puzzles) solves in 43 ms best-of-5 for the whole run, Python startup included; 20 generated minimal unique 8x8 puzzles in 10 ms, against 116 ms for sweep-style propagation and timeouts for plain backtracking. All three kit public examples match the reference outputs byte for byte. Approach scoring and the measured revisions are in [candidates.md](candidates.md).

## Run

```sh
python3 -P -s main.py   # reads /input/<id>.in, writes /output/<id>.out
python3 tests/test.py   # known puzzles, edge cases, random vs brute force, double-run identity
python3 tests/bench.py  # candidate benchmark on generated minimal 8x8 puzzles
```

`MAKEFUN_INPUT_DIR` / `MAKEFUN_OUTPUT_DIR` override the input/output directories for local runs. A read-only output directory exits 0. Python standard library only, no network, no dependencies.

## License

MIT — see [LICENSE](LICENSE).
