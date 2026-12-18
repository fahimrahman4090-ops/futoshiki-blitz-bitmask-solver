"""Futoshiki Blitz: solve a batch of Futoshiki puzzles fast.

Each cell keeps its possible values as a bitmask (bit v-1 = value v).
A work queue propagates every shrink: a singleton value leaves its
row and column, and each inequality a < b trims a below b's largest
value and b above a's smallest, carrying bounds through empty cells.
Search branches on the cell with the fewest values left (MRV),
copying the mask list, which is at most 64 small ints.

Reads /input/<id>.in, writes /output/<id>.out (stdin/stdout when run
by hand with no /input directory).
"""
import os
import sys

_PEERS = {}


def peers_for(n):
    """Row+column peers of every cell, cached per grid size."""
    peers = _PEERS.get(n)
    if peers is None:
        peers = []
        for r in range(n):
            for c in range(n):
                cell = r * n + c
                peers.append(tuple(
                    [r * n + k for k in range(n) if k != c]
                    + [k * n + c for k in range(n) if k != r]
                ))
        _PEERS[n] = peers
    return peers


def propagate(masks, peers, greater, lesser, full, queue):
    """Drain the queue of cells whose mask shrank. False = contradiction."""
    in_queue = bytearray(len(masks))
    for cell in queue:
        in_queue[cell] = 1
    push = queue.append
    while queue:
        cell = queue.pop()
        in_queue[cell] = 0
        mask = masks[cell]
        if mask == 0:
            return False
        if mask & (mask - 1) == 0:  # singleton: value leaves row+column
            for peer in peers[cell]:
                peer_mask = masks[peer]
                if peer_mask & mask:
                    peer_mask &= ~mask
                    if peer_mask == 0:
                        return False
                    masks[peer] = peer_mask
                    if not in_queue[peer]:
                        in_queue[peer] = 1
                        push(peer)
        # cell < other: other keeps only values above cell's smallest,
        # and cell keeps only values below other's largest.
        smallest = (mask & -mask).bit_length()
        above_smallest = full ^ ((1 << smallest) - 1)
        for other in greater[cell]:
            other_mask = masks[other]
            trimmed = other_mask & above_smallest
            if trimmed != other_mask:
                if trimmed == 0:
                    return False
                masks[other] = trimmed
                if not in_queue[other]:
                    in_queue[other] = 1
                    push(other)
            below_largest = (1 << (masks[other].bit_length() - 1)) - 1
            if mask & ~below_largest:
                mask &= below_largest
                if mask == 0:
                    return False
                masks[cell] = mask
                if not in_queue[cell]:
                    in_queue[cell] = 1
                    push(cell)
                smallest = (mask & -mask).bit_length()
                above_smallest = full ^ ((1 << smallest) - 1)
        # other < cell: symmetric bound from the other side.
        largest = masks[cell].bit_length()
        below_largest = (1 << (largest - 1)) - 1
        for other in lesser[cell]:
            other_mask = masks[other]
            trimmed = other_mask & below_largest
            if trimmed != other_mask:
                if trimmed == 0:
                    return False
                masks[other] = trimmed
                if not in_queue[other]:
                    in_queue[other] = 1
                    push(other)
            above_smallest = full ^ ((1 << (masks[other] & -masks[other]).bit_length()) - 1)
            mask = masks[cell]
            if mask & ~above_smallest:
                mask &= above_smallest
                if mask == 0:
                    return False
                masks[cell] = mask
                if not in_queue[cell]:
                    in_queue[cell] = 1
                    push(cell)
                largest = mask.bit_length()
                below_largest = (1 << (largest - 1)) - 1
    return True


def solve(masks, peers, greater, lesser, full):
    """Propagate, then branch MRV. Returns solved masks or None.

    Only givens and inequality endpoints can shrink anything at the
    start, so the first queue holds just those cells.
    """
    queue = [cell for cell, mask in enumerate(masks)
             if mask & (mask - 1) == 0 or greater[cell] or lesser[cell]]
    if not propagate(masks, peers, greater, lesser, full, queue):
        return None
    return search(masks, peers, greater, lesser, full)


def search(masks, peers, greater, lesser, full):
    # Pick the undecided cell with the fewest values left.
    best = -1
    best_count = 99
    for cell, mask in enumerate(masks):
        count = mask.bit_count()
        if 1 < count < best_count:
            best = cell
            best_count = count
            if count == 2:
                break
    if best < 0:
        return masks  # every cell decided
    remaining = masks[best]
    while remaining:
        bit = remaining & -remaining
        remaining ^= bit
        trial = masks[:]
        trial[best] = bit
        if propagate(trial, peers, greater, lesser, full, [best]):
            solved = search(trial, peers, greater, lesser, full)
            if solved is not None:
                return solved
    return None


def run(data):
    numbers = iter(map(int, data.split()))
    total = next(numbers, 0)
    out_lines = []
    append = out_lines.append
    for _ in range(total):
        n = next(numbers)
        k = next(numbers)
        full = (1 << n) - 1
        masks = [full] * (n * n)
        for cell in range(n * n):
            given = next(numbers)
            if given:
                masks[cell] = 1 << (given - 1)
        greater = [[] for _ in range(n * n)]
        lesser = [[] for _ in range(n * n)]
        for _ in range(k):
            r1 = next(numbers); c1 = next(numbers)
            r2 = next(numbers); c2 = next(numbers)
            small = r1 * n + c1
            big = r2 * n + c2
            greater[small].append(big)
            lesser[big].append(small)
        solved = solve(masks, peers_for(n), greater, lesser, full)
        values = [str(mask.bit_length()) for mask in solved]
        for r in range(n):
            append(" ".join(values[r * n:(r + 1) * n]))
    return "\n".join(out_lines) + ("\n" if out_lines else "")


def main():
    try:
        name = os.listdir("/input")[0]
    except (FileNotFoundError, IndexError):
        sys.stdout.write(run(sys.stdin.buffer.read()))
        return
    with open("/input/" + name, "rb") as handle:
        answer = run(handle.read())
    stem = name[:-3] if name.endswith(".in") else name
    with open("/output/" + stem + ".out", "w") as handle:
        handle.write(answer)


if __name__ == "__main__":
    main()
