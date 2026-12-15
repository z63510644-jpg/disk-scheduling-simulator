"""The four disk scheduling algorithms, kept separate from the web page.

Every function takes the same input and returns three things:

    order  the positions the head visits, starting at the starting head
    total  total head movement, in cylinders
    jump   C-SCAN only: the index in `order` where the head jumps back to the
           other edge of the disk. That jump is not serviced, so it is not
           counted in `total` (the usual convention in textbooks).

Requests are cylinder numbers between 0 and size - 1.
"""


def total_movement(order):
    """Sum of the distances between every stop and the next one."""
    return sum(abs(order[i + 1] - order[i]) for i in range(len(order) - 1))


def fcfs(requests, head):
    """First Come First Serve: serve the requests in the order they arrived."""
    order = [head] + list(requests)
    return order, total_movement(order), None


def sstf(requests, head):
    """Shortest Seek Time First: always go to the closest pending request."""
    pending = list(requests)
    order = [head]
    while pending:
        closest = min(pending, key=lambda r: abs(r - order[-1]))
        order.append(closest)
        pending.remove(closest)
    return order, total_movement(order), None


def scan(requests, head, size, direction="up"):
    """SCAN (the elevator): serve everything in one direction, travel to the
    edge of the disk, then reverse and serve what is left on the way back."""
    edge = size - 1 if direction == "up" else 0
    if direction == "up":
        ahead = sorted(r for r in requests if r >= head)
        behind = sorted((r for r in requests if r < head), reverse=True)
    else:
        ahead = sorted((r for r in requests if r <= head), reverse=True)
        behind = sorted(r for r in requests if r > head)

    order = [head] + ahead
    if behind:
        order.append(edge)      # the head travels all the way to the edge
        order += behind         # then reverses and serves the rest
    return order, total_movement(order), None


def cscan(requests, head, size, direction="up"):
    """C-SCAN: serve in one direction only. At the edge the head jumps back to
    the other edge without serving anything, then starts again in the same
    direction. The jump itself is not counted in the total movement."""
    edge = size - 1 if direction == "up" else 0
    other = 0 if direction == "up" else size - 1
    if direction == "up":
        ahead = sorted(r for r in requests if r >= head)
        behind = sorted(r for r in requests if r < head)
    else:
        ahead = sorted((r for r in requests if r <= head), reverse=True)
        behind = sorted((r for r in requests if r > head), reverse=True)

    order = [head] + ahead
    total = total_movement(order)
    jump = None
    if behind:
        order.append(edge)              # sweep to the edge of the disk
        total += abs(edge - order[-2])
        jump = len(order)               # everything from here came after the jump
        order += behind
        total += total_movement([other] + behind)   # movement of the second pass
    return order, total, jump
