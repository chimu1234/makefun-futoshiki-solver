"""Benchmark: sweep vs queue vs queue+hidden-singles on generated minimal
unique 8x8 Futoshiki puzzles (seeded). The full candidate table, including
plain backtracking and MRV-only baselines, is in candidates.md."""
import os
import random
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import main as solver  # noqa: E402

ABOVE = solver.ABOVE
BELOW = solver.BELOW


def count_solutions(n, grid, ineqs, cap=2):
    """Uniqueness check via the shipped solver's propagation, counting."""
    peers, units = solver.layout(n)
    nn = n * n
    less = [[] for _ in range(nn)]
    greater = [[] for _ in range(nn)]
    for a, b in ineqs:
        less[a].append(b)
        greater[b].append(a)
    # Reuse solve() for existence; count by forbidding the found solution
    # cell by cell is overkill here, so count with a small search instead.
    dom = [(1 << n) - 1] * nn
    for i, v in enumerate(grid):
        if v:
            dom[i] = 1 << (v - 1)
    found = []

    def propagate(dom, stack):
        inq = bytearray(nn)
        for i in stack:
            inq[i] = 1
        while stack:
            i = stack.pop()
            inq[i] = 0
            m = dom[i]
            if not m:
                return False
            if m & (m - 1) == 0:
                for p in peers[i]:
                    if dom[p] & m:
                        dom[p] &= ~m
                        if not dom[p]:
                            return False
                        if not inq[p]:
                            inq[p] = 1
                            stack.append(p)
            am = ABOVE[(m & -m).bit_length()]
            for j in less[i]:
                nd = dom[j] & am
                if nd != dom[j]:
                    if not nd:
                        return False
                    dom[j] = nd
                    if not inq[j]:
                        inq[j] = 1
                        stack.append(j)
            bm = BELOW[m.bit_length()]
            for j in greater[i]:
                nd = dom[j] & bm
                if nd != dom[j]:
                    if not nd:
                        return False
                    dom[j] = nd
                    if not inq[j]:
                        inq[j] = 1
                        stack.append(j)
        return True

    def search(dom):
        bi, bc = -1, 99
        for i in range(nn):
            c = dom[i].bit_count()
            if 1 < c < bc:
                bi, bc = i, c
        if bi < 0:
            found.append([dom[i].bit_length() for i in range(nn)])
            return len(found) >= cap
        m = dom[bi]
        while m:
            b = m & -m
            m ^= b
            nd = dom[:]
            nd[bi] = b
            if propagate(nd, [bi]) and search(nd):
                return True
        return False

    init = [i for i in range(nn)
            if dom[i] & (dom[i] - 1) == 0 or less[i] or greater[i]]
    if propagate(dom, init):
        search(dom)
    return found


def random_latin(n, rng):
    g = [0] * (n * n)
    rows = [0] * n
    cols = [0] * n

    def bt(k):
        if k == n * n:
            return True
        bi, bc = -1, None
        for i in range(n * n):
            if g[i]:
                continue
            r, c = divmod(i, n)
            cand = ((1 << n) - 1) & ~rows[r] & ~cols[c]
            if bc is None or cand.bit_count() < bc.bit_count():
                bi, bc = i, cand
                if cand.bit_count() <= 1:
                    break
        if not bc:
            return False
        vals = [v for v in range(1, n + 1) if bc >> (v - 1) & 1]
        rng.shuffle(vals)
        r, c = divmod(bi, n)
        for v in vals:
            g[bi] = v
            rows[r] |= 1 << (v - 1)
            cols[c] |= 1 << (v - 1)
            if bt(k + 1):
                return True
            g[bi] = 0
            rows[r] &= ~(1 << (v - 1))
            cols[c] &= ~(1 << (v - 1))
        return False

    bt(0)
    return g


def gen_minimal(n, rng):
    sol = random_latin(n, rng)
    ineqs = []
    for r in range(n):
        for c in range(n):
            i = r * n + c
            if c + 1 < n:
                j = i + 1
                ineqs.append((i, j) if sol[i] < sol[j] else (j, i))
            if r + 1 < n:
                j = i + n
                ineqs.append((i, j) if sol[i] < sol[j] else (j, i))
    grid = sol[:]
    alive = [True] * len(ineqs)
    items = ([("g", i) for i in range(n * n)] +
             [("k", i) for i in range(len(ineqs))])
    rng.shuffle(items)
    for kind, idx in items:
        cur = [ineqs[i] for i in range(len(ineqs)) if alive[i]]
        if kind == "g":
            if not grid[idx]:
                continue
            old = grid[idx]
            grid[idx] = 0
            if len(count_solutions(n, grid, cur)) != 1:
                grid[idx] = old
        else:
            alive[idx] = False
            cur = [ineqs[i] for i in range(len(ineqs)) if alive[i]]
            if len(count_solutions(n, grid, cur)) != 1:
                alive[idx] = True
    return grid, [ineqs[i] for i in range(len(ineqs)) if alive[i]], sol


def sweep_solve(n, grid, ineqs):
    peers, _ = solver.layout(n)
    nn = n * n
    dom = [(1 << n) - 1] * nn
    for i, v in enumerate(grid):
        if v:
            dom[i] = 1 << (v - 1)

    def propagate(dom):
        changed = True
        while changed:
            changed = False
            for i in range(nn):
                m = dom[i]
                if not m:
                    return False
                if m & (m - 1) == 0:
                    for p in peers[i]:
                        if dom[p] & m:
                            dom[p] &= ~m
                            changed = True
                            if not dom[p]:
                                return False
            for a, b in ineqs:
                ma, mb = dom[a], dom[b]
                na = ma & BELOW[mb.bit_length()]
                nb = mb & ABOVE[(ma & -ma).bit_length()]
                if na != ma:
                    if not na:
                        return False
                    dom[a] = na
                    changed = True
                if nb != mb:
                    if not nb:
                        return False
                    dom[b] = nb
                    changed = True
        return True

    def search(dom):
        bi, bc = -1, 99
        for i in range(nn):
            c = dom[i].bit_count()
            if 1 < c < bc:
                bi, bc = i, c
        if bi < 0:
            return [dom[i].bit_length() for i in range(nn)]
        m = dom[bi]
        while m:
            b = m & -m
            m ^= b
            nd = dom[:]
            nd[bi] = b
            if propagate(nd):
                got = search(nd)
                if got is not None:
                    return got
        return None

    return search(dom) if propagate(dom) else None


def main():
    rng = random.Random(20261219)
    puzzles = [gen_minimal(8, rng) for _ in range(12)]
    print("12 minimal unique 8x8 puzzles, avg givens %.1f, avg K %.1f" % (
        sum(sum(1 for v in g if v) for g, _, _ in puzzles) / 12,
        sum(len(k) for _, k, _ in puzzles) / 12))
    for name, fn in [("sweep propagation", sweep_solve),
                     ("queue + hidden singles (main.py)", solver.solve)]:
        best = 9e9
        ok = 0
        for _ in range(3):
            t = time.time()
            ok = sum(1 for g, k, sol in puzzles if fn(8, g, k) == sol)
            best = min(best, time.time() - t)
        print("%-38s %d/12  best-of-3 %.3f s" % (name, ok, best))


if __name__ == "__main__":
    main()
