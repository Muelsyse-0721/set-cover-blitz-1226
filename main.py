import os
from bisect import bisect_left


def solve_instance(u, masks_in):
    full = (1 << u) - 1
    union = 0
    for m in masks_in:
        union |= m
    if union != full:
        return -1
    if u == 0:
        return 0

    # Drop empty and duplicate subsets, then any subset contained in
    # another: replacing it by the larger one never hurts a cover.
    masks = list({m for m in masks_in if m})
    masks.sort(key=int.bit_count, reverse=True)
    kept = []
    for m in masks:
        for k in kept:
            if m & ~k == 0:
                break
        else:
            kept.append(m)
    masks = kept
    if masks[0] == full:
        return 1

    # Renumber elements by increasing frequency, so the lowest set bit of
    # the uncovered mask is a most-constrained uncovered element: that is
    # the branching element, and a good first pick for the packing bound.
    freq = [0] * u
    for m in masks:
        while m:
            b = m & -m
            freq[b.bit_length() - 1] += 1
            m ^= b
    order = sorted(range(u), key=freq.__getitem__)
    new_bit = [0] * u
    for new_pos, old in enumerate(order):
        new_bit[old] = 1 << new_pos
    remapped = []
    for m in masks:
        nm = 0
        while m:
            b = m & -m
            nm |= new_bit[b.bit_length() - 1]
            m ^= b
        remapped.append(nm)
    masks = sorted(remapped, key=int.bit_count, reverse=True)
    full = 0
    for m in masks:
        full |= m
    sizes = [m.bit_count() for m in masks]

    # Subsets covering each element (by index), and each element's
    # conflict mask: every element sharing a subset with it.
    cover_idx = [[] for _ in range(u)]
    conflict = [0] * u
    for i, m in enumerate(masks):
        mm = m
        while mm:
            b = mm & -mm
            e = b.bit_length() - 1
            cover_idx[e].append(i)
            conflict[e] |= m
            mm ^= b

    # Prefix sums of the largest subset sizes: r subsets cover at most
    # prefix[r] elements, a cheap size lower bound at any node.
    prefix = [0]
    for s in sizes:
        prefix.append(prefix[-1] + s)

    def packing(unc):
        # Greedy maximal set of uncovered elements no two of which share
        # a subset: each needs a different subset of any cover.
        cnt = 0
        rem = unc
        while rem:
            b = rem & -rem
            cnt += 1
            rem &= ~conflict[b.bit_length() - 1]
        return cnt

    # Greedy upper bound.
    unc = full
    ub = 0
    while unc:
        best_gain = -1
        best_mask = 0
        for m in masks:
            g = (m & unc).bit_count()
            if g > best_gain:
                best_gain = g
                best_mask = m
        unc &= ~best_mask
        ub += 1

    lb = packing(full)
    size_lb = bisect_left(prefix, full.bit_count())
    if size_lb > lb:
        lb = size_lb
    if lb >= ub:
        return ub

    failed = {}  # uncovered mask -> largest budget proven too small

    def search(unc, budget):
        # Can unc be covered with at most `budget` subsets?
        if not unc:
            return True
        pc = unc.bit_count()
        if budget == 1:
            for m, s in zip(masks, sizes):
                if s < pc:
                    break
                if unc & ~m == 0:
                    return True
            return False
        seen = failed.get(unc, -1)
        if seen >= budget:
            return False
        if bisect_left(prefix, pc) > budget or packing(unc) > budget:
            failed[unc] = budget
            return False

        gains = [(m & unc).bit_count() for m in masks]
        gains_sorted = sorted(gains, reverse=True)
        if gains_sorted[0] >= pc:
            return True
        # The budget largest gains must reach pc: overlaps only lose.
        if sum(gains_sorted[:budget]) < pc:
            failed[unc] = budget
            return False
        # Low-gain packing bound. Call an element low for a threshold T
        # when every subset covering it gains fewer than T new elements.
        # s pairwise-conflict-free low elements need s distinct subsets
        # of gain at most T-1, so any cover gains at most
        # (sum of the budget-s largest gains) + s*(T-1) new elements.
        for s in (1, 2, 3):
            if s > budget:
                break
            rem = pc - sum(gains_sorted[:budget - s])
            if rem <= 0:
                continue
            thresh = (rem - 1) // s + 1
            if thresh <= 1:
                continue
            covered_by_big = 0
            for m, g in zip(masks, gains):
                if g >= thresh:
                    covered_by_big |= m
                    if covered_by_big & unc == unc:
                        break
            low = unc & ~covered_by_big
            cnt = 0
            rem_mask = low
            while rem_mask and cnt < s:
                b = rem_mask & -rem_mask
                cnt += 1
                rem_mask &= ~conflict[b.bit_length() - 1]
            if cnt >= s:
                failed[unc] = budget
                return False

        # Branch over the subsets covering the rarest uncovered element,
        # best gain first. A branch whose gain plus the budget-1 largest
        # gains cannot reach pc is dead; so is a branch whose newly
        # covered part is contained in another branch's.
        e = (unc & -unc).bit_length() - 1
        min_gain = pc - sum(gains_sorted[:budget - 1])
        cands = [(gains[i], masks[i] & unc) for i in cover_idx[e]
                 if gains[i] >= min_gain]
        cands.sort(reverse=True)
        branches = []
        for _, gm in cands:
            for kept_gain in branches:
                if gm & ~kept_gain == 0:
                    break
            else:
                branches.append(gm)

        if budget == 2:
            for gm in branches:
                rest = unc & ~gm
                rpc = rest.bit_count()
                for m, s in zip(masks, sizes):
                    if s < rpc:
                        break
                    if rest & ~m == 0:
                        return True
            failed[unc] = budget
            return False
        for gm in branches:
            if search(unc & ~gm, budget - 1):
                return True
        failed[unc] = budget
        return False

    for k in range(lb, ub):
        if search(full, k):
            return k
    return ub


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    names = [n for n in os.listdir(in_dir) if n.endswith(".in")]
    if not names:
        names = os.listdir(in_dir)
    name = names[0]
    with open(os.path.join(in_dir, name), "rb") as fh:
        data = fh.read()
    nums = list(map(int, data.split()))
    pos = 0
    t = nums[pos]
    pos += 1
    answers = []
    for _ in range(t):
        u = nums[pos]
        m_count = nums[pos + 1]
        pos += 2
        masks = []
        for _ in range(m_count):
            k = nums[pos]
            pos += 1
            mask = 0
            for _ in range(k):
                mask |= 1 << nums[pos]
                pos += 1
            masks.append(mask)
        answers.append(str(solve_instance(u, masks)))
    os.makedirs(out_dir, exist_ok=True)
    out_name = name[:-3] + ".out" if name.endswith(".in") else name + ".out"
    with open(os.path.join(out_dir, out_name), "w") as fh:
        fh.write("\n".join(answers) + "\n")


if __name__ == "__main__":
    main()
