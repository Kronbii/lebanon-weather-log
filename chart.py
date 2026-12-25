"""Draw one day as an SVG chart for the reports. Follows the reader's light or dark mode. Python standard library only."""
from xml.sax.saxutils import escape

W, H, LEFT, RIGHT, TOP, BOTTOM = 760, 320, 52, 20, 74, 34
LIGHT = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
DARK = ["#338ced", "#e76624", "#00a888", "#d28e05", "#e24d8b", "#0aac23", "#9887ef", "#eb6263"]


def style():
    def colours(series, page, ink, soft, grid):
        return (f".page{{fill:{page}}}.ink{{fill:{ink}}}.soft{{fill:{soft}}}.grid{{stroke:{grid}}}.limit{{stroke:{soft}}}.ring{{stroke:{page}}}"
                + "".join(f".l{i}{{stroke:{c}}}.f{i}{{fill:{c}}}" for i, c in enumerate(series)))
    return ("<style>text{font:12px system-ui,sans-serif}.title{font-size:15px;font-weight:600}.line{fill:none;stroke-width:2;stroke-linejoin:round;"
            "stroke-linecap:round}.limit{stroke-width:1.5;stroke-dasharray:6 4}" + colours(LIGHT, "#ffffff", "#191919", "#666666", "#e4e4e4")
            + "@media(prefers-color-scheme:dark){" + colours(DARK, "#191919", "#efefef", "#9c9c9c", "#383838") + "}</style>")


def ticks(low, high):
    """About five round numbers that cover low to high."""
    span = (high - low) or 1
    step = next(m * 10 ** e for e in range(-4, 7) for m in (1, 2, 5) if span / (m * 10 ** e) <= 5)
    first, last = int(low // step), int(-(-high // step))
    return [round(i * step, 6) for i in range(first, max(last, first + 1) + 1)]


def chart(title, unit, series, kind="line", gap=60, limit=None, zero=False):
    """`series` maps a name to its points, each a (minute of the day, value).

    kind: line, dots or columns (one per hour). A line breaks where more than `gap` minutes are missing. `limit` is a
    (name, value) to compare with.
    """
    values = [v for points in series.values() for _, v in points] + ([limit[1]] if limit else []) + ([0] if zero or kind == "columns" else [])
    marks = ticks(min(values), max(values))

    def x(minute):
        return round(LEFT + (W - LEFT - RIGHT) * minute / 1440, 1)

    def y(v):
        return round(H - BOTTOM - (H - TOP - BOTTOM) * (v - marks[0]) / (marks[-1] - marks[0]), 1)

    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" aria-label="{escape(title)}">', style(),
           f'<rect class="page" width="{W}" height="{H}" rx="8"/>', f'<text class="ink title" x="16" y="26">{escape(title)}</text>',
           f'<text class="soft" x="{W - RIGHT}" y="26" text-anchor="end">{escape(unit)}</text>']
    at = 16
    if len(series) > 1:
        for i, name in enumerate(series):
            out.append(f'<rect class="f{i}" x="{at}" y="42" width="14" height="4" rx="2"/><text class="ink" x="{at + 20}" y="48">{escape(name)}</text>')
            at += 44 + 7 * len(name)
    if limit:
        out.append(f'<line class="limit" x1="{at}" x2="{at + 22}" y1="44" y2="44"/><text class="soft" x="{at + 28}" y="48">{escape(limit[0])} ({limit[1]:g})</text>')
    for v in marks:
        out.append(f'<line class="grid" x1="{LEFT}" x2="{W - RIGHT}" y1="{y(v)}" y2="{y(v)}"/>'
                   f'<text class="soft" x="{LEFT - 8}" y="{y(v) + 4}" text-anchor="end">{v:,g}</text>')
    for hour in range(0, 25, 6):
        out.append(f'<text class="soft" x="{x(hour * 60)}" y="{H - 12}" text-anchor="middle">{hour:02}:00</text>')
    if limit:
        out.append(f'<line class="limit" x1="{LEFT}" x2="{W - RIGHT}" y1="{y(limit[1])}" y2="{y(limit[1])}"/>')
    for i, points in enumerate(series.values()):
        points = sorted(points)
        if kind == "line":
            parts = [[points[0]]] if points else []
            for before, now in zip(points, points[1:]):
                if now[0] - before[0] > gap:
                    parts.append([])
                parts[-1].append(now)
            for part in parts:
                if len(part) == 1:
                    out.append(f'<circle class="f{i}" cx="{x(part[0][0])}" cy="{y(part[0][1])}" r="2.5"/>')
                else:
                    out.append(f'<polyline class="line l{i}" points="{" ".join(f"{x(m)},{y(v)}" for m, v in part)}"/>')
        elif kind == "dots":
            out += [f'<circle class="f{i} ring" stroke-width="1.5" cx="{x(m)}" cy="{y(v)}" r="5"/>' for m, v in points]
        else:
            for m, v in points:
                top, base, left = y(v), y(0), x(m // 60 * 60) + 4
                r = min(4, base - top)
                if v:
                    out.append(f'<path class="f{i}" d="M{left},{base}V{top + r}q0,{-r} {r},{-r}h{20 - 2 * r}q{r},0 {r},{r}V{base}z"/>')
    return "\n".join(out) + "\n</svg>\n"
