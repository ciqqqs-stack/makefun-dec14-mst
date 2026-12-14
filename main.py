"""Minimum spanning tree total weight (or -1), fastest-solver entry.

Reads the only file in /input (<id>.in), writes /output/<id>.out.
Input: "n m" then m lines "u v w" (0 <= u,v < n <= 50000,
0 <= w < 2^62, m <= 100000). Output: MST total weight, or -1
when disconnected; a single vertex answers 0.

Speed notes (pure Python 3.13 stdlib):
- Header first: n == 1 and m < n - 1 are answered without parsing
  the edge list at all.
- Large inputs are parsed with the C JSON scanner (spaces/newlines
  translated to commas) instead of map(int, split()); small inputs
  use map(int, split()) to avoid the json import cost.
- Each edge is packed into one int, (w << 32) + (u << 16) + v
  (u, v < 65536), so ordering edges is a single list.sort() of ints
  and Kruskal decodes with shifts/masks.
- Ordering shortcuts, chosen from a ~512-edge sample:
  * m == n - 1: no sort (a tree's edges are all taken; a cycle
    means disconnected).
  * sample already monotonic: list.sort() (Timsort exploits runs).
  * few distinct weights in the sample: bucket edges by weight in
    one pass instead of sorting (aborts to sort if the full input
    turns out to have very many distinct weights).
  * dense graph (m >= 6n): partition around a sampled pivot so
    only the lightest slice is sorted first; if that slice does
    not connect the graph, the rest is sorted and Kruskal resumes
    with the same union-find state.
- Kruskal with union by size stored as negative sizes in the
  parent array and path halving, inlined finds, and an early exit
  the moment n - 1 edges are taken (the tree is complete).
"""

import os

INPUT_DIR = "/input"
OUTPUT_DIR = "/output"
_TABLE = bytes.maketrans(b" \n", b",,")


def _kruskal(edges, parent, total, taken, need):
    """Run Kruskal over pre-ordered packed edges; resume-friendly."""
    for key in edges:
        ru = (key >> 16) & 65535
        rv = key & 65535
        while parent[ru] >= 0:
            p = parent[ru]
            if parent[p] >= 0:
                parent[ru] = parent[p]
            ru = p
        while parent[rv] >= 0:
            p = parent[rv]
            if parent[p] >= 0:
                parent[rv] = parent[p]
            rv = p
        if ru != rv:
            if parent[ru] > parent[rv]:  # ru = larger component
                ru, rv = rv, ru
            parent[ru] += parent[rv]
            parent[rv] = ru
            total += key >> 32
            taken += 1
            if taken == need:
                break
    return total, taken


def solve(data):
    nl = data.find(b"\n")
    head = data[:nl].split()
    n = int(head[0])
    m = int(head[1])
    if n == 1:
        return 0
    need = n - 1
    if m < need:
        return -1

    if len(data) > 1200000:
        from json import loads

        it = iter(loads(b"[" + data.translate(_TABLE)[:-1] + b"]"))
    else:
        it = map(int, data.split())
    next(it)
    next(it)
    edges = [(w << 32) + (u << 16) + v for u, v, w in zip(it, it, it)]

    parent = [-1] * n

    if m == need:
        total, taken = _kruskal(edges, parent, 0, 0, need)
        return total if taken == need else -1

    step = m // 512 or 1
    sample = edges[::step]
    if sample == sorted(sample) or sample == sorted(sample, reverse=True):
        edges.sort()
        total, taken = _kruskal(edges, parent, 0, 0, need)
        return total if taken == need else -1

    if len({e >> 32 for e in sample}) <= 400:
        buckets = {}
        for e in edges:
            w = e >> 32
            b = buckets.get(w)
            if b is None:
                if len(buckets) >= 20000:
                    buckets = None
                    break
                buckets[w] = [e]
            else:
                b.append(e)
        if buckets is not None:
            ordered = [e for w in sorted(buckets) for e in buckets[w]]
            total, taken = _kruskal(ordered, parent, 0, 0, need)
            return total if taken == need else -1
        # Too many distinct weights after all: fall through to sort.

    if m >= 6 * n:
        target = min(m // 2, max(8 * n, m // 4))
        pivot = sorted(sample)[len(sample) * target // m]
        small = [e for e in edges if e <= pivot]
        if len(small) * 4 <= m * 3:
            small.sort()
            total, taken = _kruskal(small, parent, 0, 0, need)
            if taken == need:
                return total
            rest = [e for e in edges if e > pivot]
            rest.sort()
            total, taken = _kruskal(rest, parent, total, taken, need)
            return total if taken == need else -1

    edges.sort()
    total, taken = _kruskal(edges, parent, 0, 0, need)
    return total if taken == need else -1


def main():
    name = os.listdir(INPUT_DIR)[0]
    with open(os.path.join(INPUT_DIR, name), "rb") as f:
        data = f.read()
    ans = solve(data)
    out = os.path.join(OUTPUT_DIR, name.rsplit(".", 1)[0] + ".out")
    try:
        with open(out, "wb") as f:
            f.write(b"%d\n" % ans)
    except FileNotFoundError:
        os.makedirs(OUTPUT_DIR, exist_ok=True)
        with open(out, "wb") as f:
            f.write(b"%d\n" % ans)


if __name__ == "__main__":
    main()
