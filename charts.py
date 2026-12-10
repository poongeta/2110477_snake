import csv
from pathlib import Path

RESULTS = Path(__file__).parent / "results"
WIDTH = 560
HEIGHT = 340
LEFT = 56
RIGHT = 24
TOP = 84
BOTTOM = 44
BAR = 24

STYLE = """<style>
svg { --surface: #ffffff; --ink: #191919; --ink-2: #666666; --grid: #e7e7e7; --axis: #c2c2c2;
      --series-1: #257de0; --series-2: #f47230; font-family: system-ui, -apple-system, "Segoe UI", sans-serif; }
@media (prefers-color-scheme: dark) {
  svg { --surface: #191919; --ink: #efefef; --ink-2: #9c9c9c; --grid: #303030; --axis: #474747;
        --series-1: #338ced; --series-2: #e76624; }
}
.title { font-size: 16px; font-weight: 600; fill: var(--ink); }
.subtitle, .tick, .legend { font-size: 12px; fill: var(--ink-2); }
.value { font-size: 12px; font-weight: 600; fill: var(--ink); }
.inside { font-size: 11px; font-weight: 600; fill: #ffffff; }
.name { font-size: 13px; fill: var(--ink); }
</style>"""


def latest_rows(rival="v0"):
    with (RESULTS / "summary.csv").open(newline="") as file:
        rows = [row for row in csv.DictReader(file) if row["rival"] == rival]
    latest = {}
    for row in rows:
        latest[row["version"]] = row
    return [latest[version] for version in sorted(latest)]


def column(x, top, bottom, color, tip, round_top=True):
    radius = min(4, (bottom - top) / 2) if round_top else 0
    shape = (
        f"M{x},{bottom} V{top + radius} Q{x},{top} {x + radius},{top} H{x + BAR - radius} "
        f"Q{x + BAR},{top} {x + BAR},{top + radius} V{bottom} Z"
    )
    return f'<path d="{shape}" fill="var({color})"><title>{tip}</title></path>'


def frame(title, subtitle, top_value, ticks, tick_text, names, body):
    plot_height = HEIGHT - TOP - BOTTOM
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {HEIGHT}" width="{WIDTH}" height="{HEIGHT}" '
        f'role="img" aria-label="{title}">',
        STYLE,
        f'<rect width="{WIDTH}" height="{HEIGHT}" fill="var(--surface)"/>',
        f'<text class="title" x="{LEFT}" y="28">{title}</text>',
        f'<text class="subtitle" x="{LEFT}" y="48">{subtitle}</text>',
    ]
    for tick in ticks:
        y = TOP + plot_height * (1 - tick / top_value)
        line = "--axis" if tick == 0 else "--grid"
        parts.append(f'<line x1="{LEFT}" x2="{WIDTH - RIGHT}" y1="{y}" y2="{y}" stroke="var({line})" stroke-width="1"/>')
        parts.append(f'<text class="tick" x="{LEFT - 8}" y="{y + 4}" text-anchor="end">{tick_text(tick)}</text>')
    for x, name in names:
        parts.append(f'<text class="name" x="{x + BAR / 2}" y="{HEIGHT - BOTTOM + 20}" text-anchor="middle">{name}</text>')
    parts += body
    parts.append("</svg>")
    return "\n".join(parts)


def slots(count):
    width = WIDTH - LEFT - RIGHT
    step = width / count
    return [LEFT + step * index + (step - BAR) / 2 for index in range(count)]


def win_rate_chart(rows, rival="v0"):
    plot_height = HEIGHT - TOP - BOTTOM
    bottom = TOP + plot_height
    xs = slots(len(rows))
    body = []
    for x, row in zip(xs, rows):
        rate = float(row["win_rate"]) * 100
        top = TOP + plot_height * (1 - rate / 100)
        tip = f'{row["version"]}: {row["wins"]} wins, {row["losses"]} losses, {row["draws"]} draws in {row["games"]} games'
        body.append(column(x, top, bottom, "--series-1", tip))
        body.append(f'<text class="value" x="{x + BAR / 2}" y="{top - 8}" text-anchor="middle">{rate:.0f}%</text>')
    games = rows[0]["games"]
    return frame(
        f"Win rate against {rival}",
        f"{games} games per version, sides swapped each game; 50% would mean no better than {rival}",
        100,
        [0, 25, 50, 75, 100],
        lambda tick: f"{tick}%",
        [(x, row["version"]) for x, row in zip(xs, rows)],
        body,
    )


def deaths_chart(rows):
    plot_height = HEIGHT - TOP - BOTTOM
    bottom = TOP + plot_height
    most = max(int(row["starved"]) + int(row["collided"]) for row in rows)
    top_value = max(10, -(-most // 10) * 10)
    ticks = list(range(0, top_value + 1, top_value // 5 if top_value >= 50 else 10))
    xs = slots(len(rows))
    body = [
        f'<rect x="{LEFT}" y="60" width="10" height="10" rx="2" fill="var(--series-1)"/>',
        f'<text class="legend" x="{LEFT + 16}" y="69">Hit a wall or snake</text>',
        f'<rect x="{LEFT + 150}" y="60" width="10" height="10" rx="2" fill="var(--series-2)"/>',
        f'<text class="legend" x="{LEFT + 166}" y="69">Starved</text>',
    ]
    for x, row in zip(xs, rows):
        collided = int(row["collided"])
        starved = int(row["starved"])
        collided_top = bottom - plot_height * collided / top_value
        starved_top = collided_top - plot_height * starved / top_value
        name = row["version"]
        if collided:
            body.append(column(x, collided_top, bottom, "--series-1", f"{name}: {collided} deaths from collisions", not starved))
            if starved and bottom - collided_top >= 18:
                body.append(f'<text class="inside" x="{x + BAR / 2}" y="{collided_top + 13}" text-anchor="middle">{collided}</text>')
        if starved:
            starved_bottom = collided_top - 2 if collided else bottom
            body.append(column(x, starved_top, starved_bottom, "--series-2", f"{name}: {starved} deaths from starving"))
            if collided and starved_bottom - starved_top >= 18:
                body.append(f'<text class="inside" x="{x + BAR / 2}" y="{starved_top + 13}" text-anchor="middle">{starved}</text>')
        total_top = starved_top if starved else collided_top
        body.append(f'<text class="value" x="{x + BAR / 2}" y="{total_top - 8}" text-anchor="middle">{collided + starved}</text>')
    games = rows[0]["games"]
    return frame(
        "How each version died against v0",
        f"Deaths out of {games} games; the number on top is the total",
        top_value,
        ticks,
        str,
        [(x, row["version"]) for x, row in zip(xs, rows)],
        body,
    )


def ga_rows():
    with (RESULTS / "ga_log.csv").open(newline="") as file:
        return list(csv.DictReader(file))


def fitness_chart(rows):
    plot_height = HEIGHT - TOP - BOTTOM
    width = WIDTH - LEFT - RIGHT
    step = width / len(rows)
    xs = [LEFT + step * index + step / 2 for index in range(len(rows))]
    ys = [TOP + plot_height * (1 - float(row["win_rate"])) for row in rows]
    baseline = TOP + plot_height / 2
    body = [
        f'<line x1="{LEFT}" x2="{WIDTH - RIGHT}" y1="{baseline}" y2="{baseline}" stroke="var(--series-2)" '
        f'stroke-width="1.5" stroke-dasharray="5 4"/>',
        f'<rect x="{LEFT}" y="60" width="10" height="10" rx="2" fill="var(--series-1)"/>',
        f'<text class="legend" x="{LEFT + 16}" y="69">Best weights so far</text>',
        f'<rect x="{LEFT + 150}" y="64" width="10" height="2" fill="var(--series-2)"/>',
        f'<text class="legend" x="{LEFT + 166}" y="69">v2 level (50%)</text>',
        f'<polyline points="{" ".join(f"{x},{y}" for x, y in zip(xs, ys))}" fill="none" stroke="var(--series-1)" '
        f'stroke-width="2" stroke-linejoin="round"/>',
    ]
    for x, y, row in zip(xs, ys, rows):
        weights = ", ".join(f"{gene} {row[gene]}" for gene in ("space", "length", "health", "food"))
        tip = f'generation {row["generation"]}: {float(row["win_rate"]):.0%} against v2 ({weights})'
        body.append(f'<circle cx="{x}" cy="{y}" r="3.5" fill="var(--series-1)"><title>{tip}</title></circle>')
    body.append(
        f'<text class="value" x="{xs[-1]}" y="{ys[-1] - 10}" text-anchor="middle">{float(rows[-1]["win_rate"]):.0%}</text>'
    )
    every = max(1, -(-len(rows) // 15))
    names = [(x - BAR / 2, row["generation"]) for index, (x, row) in enumerate(zip(xs, rows)) if index % every == 0]
    return frame(
        "GA fitness: win rate against v2 by generation",
        "Best weights found so far, scored on the same games every time",
        100,
        [0, 25, 50, 75, 100],
        lambda tick: f"{tick}%",
        names,
        body,
    )


def main():
    rows = latest_rows()
    (RESULTS / "win_rate.svg").write_text(win_rate_chart(rows), encoding="utf-8")
    (RESULTS / "deaths.svg").write_text(deaths_chart(rows), encoding="utf-8")
    print("wrote", RESULTS / "win_rate.svg", "and", RESULTS / "deaths.svg")
    rows_v2 = latest_rows("v2")
    if rows_v2:
        (RESULTS / "win_rate_vs_v2.svg").write_text(win_rate_chart(rows_v2, "v2"), encoding="utf-8")
        print("wrote", RESULTS / "win_rate_vs_v2.svg")
    if (RESULTS / "ga_log.csv").exists():
        (RESULTS / "ga_fitness.svg").write_text(fitness_chart(ga_rows()), encoding="utf-8")
        print("wrote", RESULTS / "ga_fitness.svg")


if __name__ == "__main__":
    main()