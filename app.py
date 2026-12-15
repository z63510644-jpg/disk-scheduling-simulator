"""SeekLab - a disk scheduling simulator (Operating Systems project #9).

The four algorithms live in scheduling.py. This file is only the web page:
it reads the form, runs all four algorithms on the same input, and draws the
head movement of each one as an SVG chart.
"""

import re

from flask import Flask, render_template, request

import scheduling

app = Flask(__name__)

# Shown when the page first opens: the classic textbook queue, so the numbers
# can be checked by hand.
DEFAULT_QUEUE = "98, 183, 37, 122, 14, 124, 65, 67"
DEFAULT_HEAD = 53
DEFAULT_SIZE = 200

ALGORITHMS = [
    ("FCFS", "First Come First Serve",
     "Serves requests in arrival order. Fair, but the head travels far.", scheduling.fcfs),
    ("SSTF", "Shortest Seek Time First",
     "Always goes to the closest request. Short total, but far requests can starve.", scheduling.sstf),
    ("SCAN", "SCAN (elevator)",
     "Serves in one direction up to the edge of the disk, then reverses.", scheduling.scan),
    ("C-SCAN", "Circular SCAN",
     "Serves in one direction only, then jumps back to the other edge and carries on.", scheduling.cscan),
]


def parse_form(form):
    """Read the form and return (queue, head, size, direction) or an error."""
    raw = form.get("queue", "")
    parts = [p for p in re.split(r"[,\s]+", raw.strip()) if p]
    try:
        requests = [int(p) for p in parts]
        head = int(form.get("head", DEFAULT_HEAD))
        size = int(form.get("size", DEFAULT_SIZE))
    except ValueError:
        return None, "Numbers only, please: the queue as whole numbers separated by commas."

    direction = "down" if form.get("direction") == "down" else "up"

    if not requests:
        return None, "Add at least one request to the queue."
    if len(requests) > 60:
        return None, "Keep the queue under 60 requests so the chart stays readable."
    if size < 2:
        return None, "The disk needs at least 2 cylinders."
    if not 0 <= head <= size - 1:
        return None, f"The starting head must be between 0 and {size - 1}."
    if any(r < 0 or r > size - 1 for r in requests):
        return None, f"Every request must be between 0 and {size - 1}."

    return (requests, head, size, direction), None


def head_path_svg(order, jump, size, width=560, height=240):
    """Draw one algorithm's head movement: steps on the x axis, cylinders on
    the y axis, one line through every stop the head makes."""
    left, right, top, bottom = 52, 18, 16, 30
    plot_w = width - left - right
    plot_h = height - top - bottom
    steps = max(len(order) - 1, 1)

    def px(i):
        return left + plot_w * i / steps

    def py(cylinder):
        return top + plot_h * (1 - cylinder / max(size - 1, 1))

    svg = []
    for fraction in (0, 0.25, 0.5, 0.75, 1):
        cylinder = round(fraction * (size - 1))
        y = py(cylinder)
        svg.append(f'<line class="grid" x1="{left}" y1="{y:.1f}" x2="{left + plot_w}" y2="{y:.1f}"/>')
        svg.append(f'<text class="tick" x="{left - 8}" y="{y + 4:.1f}" text-anchor="end">{cylinder}</text>')
    svg.append(f'<text class="tick" x="{left}" y="{height - 8}" text-anchor="start">start</text>')
    svg.append(f'<text class="tick" x="{left + plot_w}" y="{height - 8}" text-anchor="end">{steps} steps</text>')

    points = [(px(i), py(c)) for i, c in enumerate(order)]

    if jump is None:
        solid = " ".join(f"{x:.1f},{y:.1f}" for x, y in points)
        svg.append(f'<polyline class="path" points="{solid}"/>')
    else:
        # The C-SCAN jump back to the other edge is drawn dashed and is not
        # part of the movement total.
        first = " ".join(f"{x:.1f},{y:.1f}" for x, y in points[:jump])
        second = " ".join(f"{x:.1f},{y:.1f}" for x, y in points[jump - 1:])
        svg.append(f'<polyline class="path" points="{first}"/>')
        svg.append(f'<polyline class="jump" points="{second}"/>')

    for i, (x, y) in enumerate(points):
        if i == 0:
            svg.append(f'<circle class="start" cx="{x:.1f}" cy="{y:.1f}" r="5"/>')
        else:
            svg.append(f'<circle class="stop" cx="{x:.1f}" cy="{y:.1f}" r="3"/>')

    return (
        f'<svg class="path-chart" viewBox="0 0 {width} {height}" '
        f'preserveAspectRatio="none" role="img">' + "".join(svg) + "</svg>"
    )


@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST" and request.form.get("example") == "1":
        form = {"queue": DEFAULT_QUEUE, "head": str(DEFAULT_HEAD), "size": str(DEFAULT_SIZE), "direction": "up"}
    elif request.method == "POST":
        form = request.form
    else:
        form = {"queue": DEFAULT_QUEUE, "head": str(DEFAULT_HEAD), "size": str(DEFAULT_SIZE), "direction": "up"}

    parsed, error = parse_form(form)
    if error:
        return render_template("index.html", form=form, error=error, results=None)

    requests, head, size, direction = parsed
    results = []
    for short, full, description, algorithm in ALGORITHMS:
        if short in ("SCAN", "C-SCAN"):
            order, total, jump = algorithm(requests, head, size, direction)
        else:
            order, total, jump = algorithm(requests, head)
        results.append({
            "short": short,
            "full": full,
            "description": description,
            "total": total,
            "average": total / len(requests),
            "sequence": " → ".join(str(c) for c in order),
            "svg": head_path_svg(order, jump, size),
        })

    best = min(r["total"] for r in results)
    worst = max(r["total"] for r in results) or 1
    for r in results:
        r["bar"] = round(100 * r["total"] / worst)
        r["is_best"] = r["total"] == best

    return render_template(
        "index.html",
        form=form,
        error=None,
        results=results,
        requests=requests,
        head=head,
        size=size,
        direction=direction,
    )


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
