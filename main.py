# Futoshiki Blitz solver: queue-driven bitmask propagation + hidden singles.
# Each cell's possible values are a bitmask. A work queue holds the cells
# whose mask shrank: a single value leaves its row and column, and each
# inequality a < b trims a below b's largest value and b above a's smallest,
# so bounds travel through empty cells instead of waiting for them to fill.
# When the queue drains, a hidden-single scan (two bitmask ORs per row and
# column) assigns any value that fits in only one cell of its row or column,
# then propagation resumes. Search branches on the cell with the fewest
# values left, most inequality neighbours first on ties, copying the masks.
# Reads /input/<id>.in (MAKEFUN_INPUT_DIR overrides), writes the solved
# grids to /output/<id>.out (MAKEFUN_OUTPUT_DIR overrides).
import os

ABOVE = [0] * 10
BELOW = [0] * 10
for _v in range(10):
    ABOVE[_v] = sum(1 << (x - 1) for x in range(_v + 1, 10))
    BELOW[_v] = sum(1 << (x - 1) for x in range(1, _v))

LAYOUT = {}


def layout(n):
    got = LAYOUT.get(n)
    if got is None:
        peers = []
        for r in range(n):
            for c in range(n):
                peers.append(tuple(
                    [r * n + cc for cc in range(n) if cc != c] +
                    [rr * n + c for rr in range(n) if rr != r]))
        units = ([tuple(r * n + c for c in range(n)) for r in range(n)] +
                 [tuple(r * n + c for r in range(n)) for c in range(n)])
        got = (peers, units)
        LAYOUT[n] = got
    return got


def solve(n, grid, ineqs):
    peers, units = layout(n)
    nn = n * n
    full = (1 << n) - 1
    less = [[] for _ in range(nn)]
    greater = [[] for _ in range(nn)]
    for a, b in ineqs:
        less[a].append(b)
        greater[b].append(a)
    less = [tuple(x) for x in less]
    greater = [tuple(x) for x in greater]
    deg = [len(less[i]) + len(greater[i]) for i in range(nn)]
    dom = [full] * nn
    for i, v in enumerate(grid):
        if v:
            dom[i] = 1 << (v - 1)

    def propagate(dom, stack):
        inq = bytearray(nn)
        for i in stack:
            inq[i] = 1
        while True:
            while stack:
                i = stack.pop()
                inq[i] = 0
                m = dom[i]
                if not m:
                    return False
                if m & (m - 1) == 0:
                    nm = ~m
                    for p in peers[i]:
                        d = dom[p]
                        if d & m:
                            d &= nm
                            dom[p] = d
                            if not d:
                                return False
                            if not inq[p]:
                                inq[p] = 1
                                stack.append(p)
                if less[i] or greater[i]:
                    am = ABOVE[(m & -m).bit_length()]
                    for j in less[i]:
                        d = dom[j]
                        nd = d & am
                        if nd != d:
                            if not nd:
                                return False
                            dom[j] = nd
                            if not inq[j]:
                                inq[j] = 1
                                stack.append(j)
                    bm = BELOW[m.bit_length()]
                    for j in greater[i]:
                        d = dom[j]
                        nd = d & bm
                        if nd != d:
                            if not nd:
                                return False
                            dom[j] = nd
                            if not inq[j]:
                                inq[j] = 1
                                stack.append(j)
            added = False
            for unit in units:
                once = 0
                twice = 0
                singles = 0
                for i in unit:
                    m = dom[i]
                    twice |= once & m
                    once |= m
                    if m & (m - 1) == 0:
                        singles |= m
                hs = once & ~twice & ~singles
                while hs:
                    b = hs & -hs
                    hs ^= b
                    for i in unit:
                        if dom[i] & b:
                            dom[i] = b
                            added = True
                            if not inq[i]:
                                inq[i] = 1
                                stack.append(i)
                            break
            if not added:
                return True

    def search(dom):
        bi = -1
        bc = 99
        bd = -1
        for i in range(nn):
            c = dom[i].bit_count()
            if c > 1 and (c < bc or (c == bc and deg[i] > bd)):
                bi = i
                bc = c
                bd = deg[i]
        if bi < 0:
            return dom
        m = dom[bi]
        while m:
            b = m & -m
            m ^= b
            nd = dom[:]
            nd[bi] = b
            if propagate(nd, [bi]):
                got = search(nd)
                if got is not None:
                    return got
        return None

    init = [i for i in range(nn)
            if dom[i] & (dom[i] - 1) == 0 or less[i] or greater[i]]
    if propagate(dom, init):
        got = search(dom)
        if got is not None:
            return [got[i].bit_length() for i in range(nn)]
    return [0] * nn


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    try:
        names = os.listdir(in_dir)
    except OSError:
        return
    for name in names:
        if not name.endswith(".in"):
            continue
        with open(os.path.join(in_dir, name), "rb") as f:
            data = list(map(int, f.read().split()))
        out = []
        pos = 1
        for _ in range(data[0]):
            n, k = data[pos], data[pos + 1]
            pos += 2
            grid = data[pos:pos + n * n]
            pos += n * n
            ineqs = []
            for _ in range(k):
                r1, c1, r2, c2 = data[pos:pos + 4]
                pos += 4
                ineqs.append((r1 * n + c1, r2 * n + c2))
            sol = solve(n, grid, ineqs)
            for r in range(n):
                out.append(" ".join(map(str, sol[r * n:(r + 1) * n])))
        try:
            os.makedirs(out_dir, exist_ok=True)
            with open(os.path.join(out_dir, name[:-3] + ".out"), "w") as f:
                f.write("\n".join(out) + "\n")
        except OSError:
            pass  # read-only output directory: exit 0


if __name__ == "__main__":
    main()
