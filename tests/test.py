"""Tests for main.py: known puzzles, edge cases, random puzzles checked
against a brute-force reference, double-run identity, read-only output."""
import itertools
import os
import random
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import main as solver  # noqa: E402


def brute(n, grid, ineqs):
    """All solutions by row-permutation enumeration (small N only)."""
    perms = list(itertools.permutations(range(1, n + 1)))
    sols = []
    rows = []

    def bt(r, col_used):
        if r == n:
            flat = [rows[rr][c] for rr in range(n) for c in range(n)]
            if all(flat[a] < flat[b] for a, b in ineqs):
                sols.append(flat)
            return
        for p in perms:
            if any(grid[r * n + c] and grid[r * n + c] != p[c]
                   for c in range(n)):
                continue
            if any(col_used[c] >> (p[c] - 1) & 1 for c in range(n)):
                continue
            rows.append(p)
            bt(r + 1, [col_used[c] | (1 << (p[c] - 1)) for c in range(n)])
            rows.pop()

    bt(0, [0] * n)
    return sols


def check(n, grid, ineqs, expected=None):
    got = solver.solve(n, grid, ineqs)
    sols = brute(n, grid, ineqs)
    assert got in sols, (n, grid, ineqs, got, sols)
    if expected is not None:
        assert got == expected, (got, expected)
        assert len(sols) == 1
    return got


def main():
    # Brief sample (unique).
    check(4, [0, 0, 0, 0, 3, 0, 0, 0, 4, 0, 0, 0, 0, 0, 0, 0],
          [(0, 1), (1, 2), (2, 3), (6, 7), (11, 10), (13, 12)],
          [1, 2, 3, 4, 3, 4, 1, 2, 4, 3, 2, 1, 2, 1, 4, 3])
    # K = 0, givens only (unique Latin completion).
    check(4, [1, 2, 0, 0, 3, 4, 0, 0, 0, 0, 4, 3, 0, 0, 2, 1], [],
          [1, 2, 3, 4, 3, 4, 1, 2, 2, 1, 4, 3, 4, 3, 2, 1])
    # Already solved grid, no inequalities.
    full = [1, 2, 3, 4, 2, 3, 4, 1, 3, 4, 1, 2, 4, 1, 2, 3]
    check(4, full, [], full)
    # No givens, inequality chain across the first row.
    got = check(4, [0] * 16, [(0, 1), (1, 2), (2, 3)])
    assert got[:4] == [1, 2, 3, 4]
    # Non-adjacent inequality (spec allows any two cells).
    got = check(4, [0] * 16, [(15, 0)])
    assert got[15] < got[0]

    # Random small puzzles vs brute force: solution must be a real one.
    rng = random.Random(20261219)
    for trial in range(60):
        n = 4
        sol = [((r + c) % n) + 1 for r in range(n) for c in range(n)]
        rows = list(range(n)); rng.shuffle(rows)
        cols = list(range(n)); rng.shuffle(cols)
        vals = list(range(1, n + 1)); rng.shuffle(vals)
        sol = [vals[sol[rows[r] * n + cols[c]] - 1]
               for r in range(n) for c in range(n)]
        grid = [v if rng.random() < 0.4 else 0 for v in sol]
        ineqs = []
        for _ in range(rng.randrange(0, 9)):
            a, b = rng.randrange(n * n), rng.randrange(n * n)
            if a != b and sol[a] < sol[b]:
                ineqs.append((a, b))
        check(n, grid, ineqs)

    # End to end through files, twice: identical bytes both runs.
    batch = ("2\n4 6\n0 0 0 0\n3 0 0 0\n4 0 0 0\n0 0 0 0\n"
             "0 0 0 1\n0 1 0 2\n0 2 0 3\n1 2 1 3\n2 3 2 2\n3 1 3 0\n"
             "4 0\n1 2 3 4\n2 3 4 1\n3 4 1 2\n4 1 2 3\n")
    with tempfile.TemporaryDirectory() as td:
        in_dir = os.path.join(td, "in")
        out_dir = os.path.join(td, "out")
        os.makedirs(in_dir)
        with open(os.path.join(in_dir, "case.in"), "w") as f:
            f.write(batch)
        env = dict(os.environ, MAKEFUN_INPUT_DIR=in_dir,
                   MAKEFUN_OUTPUT_DIR=out_dir)
        outs = []
        for _ in range(2):
            subprocess.run([sys.executable, "-P", "-s",
                            os.path.join(ROOT, "main.py")],
                           env=env, check=True)
            with open(os.path.join(out_dir, "case.out"), "rb") as f:
                outs.append(f.read())
        assert outs[0] == outs[1]
        assert outs[0].decode() == (
            "1 2 3 4\n3 4 1 2\n4 3 2 1\n2 1 4 3\n"
            "1 2 3 4\n2 3 4 1\n3 4 1 2\n4 1 2 3\n")
        # Read-only output directory: exit 0.
        os.chmod(out_dir, 0o555)
        try:
            r = subprocess.run([sys.executable, "-P", "-s",
                                os.path.join(ROOT, "main.py")], env=env)
            assert r.returncode == 0
        finally:
            os.chmod(out_dir, 0o755)
    print("all tests passed")


if __name__ == "__main__":
    main()
