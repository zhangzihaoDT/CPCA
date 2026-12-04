"""Render CPCA annual retail calendars from the published briefing export."""

import argparse
import calendar
import json
import math
from datetime import date, timedelta
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
from matplotlib import cm, colors, pyplot as plt
from matplotlib.font_manager import FontProperties
from matplotlib.patches import Rectangle


PROJECT = Path(__file__).resolve().parents[4]
METRICS = {"passenger": "乘用车", "nev": "新能源乘用车"}
BACKGROUND = "#F8F6F0"
GRAPHITE = "#556270"


def render(year, intervals, cutoff, limit, metric, font, destination):
    fig = plt.figure(figsize=(15, 7.4), facecolor=BACKGROUND)
    ax = fig.add_axes([.064, .17, .901, .67])
    ax.set(xlim=(0, 31), ylim=(12, 0))
    ax.set_axis_off()
    fig.text(.025, .936, f"{year} CPCA {METRICS[metric]}零售日历",
             fontproperties=font, fontsize=25, color="#202e3b")
    fig.text(.025, .883, f"正式数据截至 {cutoff.isoformat()}  ·  色深和数字表示完整区间零售总量",
             fontproperties=font, fontsize=12, color=GRAPHITE)

    for day in range(1, 32):
        ax.text(day - .5, -.24, str(day), ha="center", va="center", color=GRAPHITE, fontsize=10)
    for month in range(1, 13):
        ax.text(-.43, month - .5, f"{month:02} 月", fontproperties=font,
                ha="right", va="center", fontsize=11, color="#263746")
        month_days = calendar.monthrange(year, month)[1]
        for day in range(1, 32):
            fill = "#dbdedf"
            if day <= month_days:
                fill = "#eceff1" if date(year, month, day) > cutoff else "#fffdf7"
            ax.add_patch(Rectangle((day - 1, month - 1), 1, 1,
                                   facecolor=fill, edgecolor="#e1e4e4", linewidth=.6))

    norm = colors.Normalize(0, limit)
    cmap = plt.colormaps["Blues"]
    covered = set()
    for start, end, value in intervals:
        segment = start
        while segment <= end:
            month_end = segment.replace(day=calendar.monthrange(segment.year, segment.month)[1])
            stop = min(end, month_end)
            if segment.year == year:
                days = (stop - segment).days + 1
                covered.update(segment + timedelta(days=i) for i in range(days))
                ax.add_patch(Rectangle((segment.day - .965, segment.month - .87),
                                       days - .07, .74, color=cmap(norm(value)), linewidth=0))
                if stop == end:
                    label = f"{value:.1f}" if start.month == end.month and start.year == end.year else f"{value:.1f}*"
                    ax.text((segment.day + stop.day - 1) / 2, segment.month - .5, label,
                            ha="center", va="center", fontsize=11,
                            color="white" if value >= .58 * limit else "#102d44")
            segment = stop + timedelta(days=1)

    bar = fig.colorbar(cm.ScalarMappable(norm=norm, cmap=cmap),
                       cax=fig.add_axes([.065, .091, .25, .022]))
    bar.outline.set_visible(False)
    bar.ax.tick_params(labelsize=9, length=0, colors=GRAPHITE)
    fig.text(.33, .095, "区间总销量（万辆）", fontproperties=font, color=GRAPHITE, fontsize=11)
    fig.text(.965, .095, "米白 缺区间   浅灰 尚无报告   深灰 无此日期",
             ha="right", fontproperties=font, color=GRAPHITE, fontsize=10)
    if any((start.year, start.month) != (end.year, end.month) for start, end, _ in intervals):
        fig.text(.965, .05, "* 跨月或跨年区间的完整销量标在区间结束处",
                 ha="right", fontproperties=font, color=GRAPHITE, fontsize=10)
    fig.savefig(destination, dpi=160)
    plt.close(fig)
    print(f"{year}: {len(intervals)} 个区间，覆盖 {len(covered)} 天，色标 0–{limit} 万辆，{destination}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("years", nargs="+", type=int)
    parser.add_argument("--metric", choices=METRICS, default="passenger")
    parser.add_argument("--source", type=Path, default=PROJECT.parent / "exports/cpca/briefing.v1.json")
    parser.add_argument("--output-dir", type=Path, default=PROJECT / "reports")
    parser.add_argument("--font", type=Path)
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()
    metric_key = f"{args.metric}_retail"
    data = json.loads(args.source.read_text(encoding="utf-8"))
    cutoff = date.fromisoformat(data["latest_edition"])
    intervals = []
    for edition in data["editions"]:
        for section in edition["sections"]:
            metric = section["metrics"].get(metric_key)
            if section["key"] == "week" and metric is not None:
                period = section["period"]
                intervals.append((date.fromisoformat(period["start"]),
                                  date.fromisoformat(period["end"]), metric["value"]))

    charts = []
    suffix = "nev-retail" if args.metric == "nev" else "retail"
    for year in dict.fromkeys(args.years):
        rows = sorted(row for row in intervals if row[0].year <= year <= row[1].year)
        if not rows:
            parser.error(f"{year} 年无可用区间")
        if any(current[0] <= previous[1] for previous, current in zip(rows, rows[1:])):
            parser.error(f"{year} 年的最新区间有重叠，无法在一行准确呈现")
        destination = args.output_dir / f"cpca-{year}-{suffix}-calendar.png"
        if destination.exists() and not args.overwrite:
            parser.error(f"{destination} 已存在，重绘时使用 --overwrite")
        charts.append((year, rows, destination))

    limit = max(10, 10 * math.ceil(max(row[2] for _, rows, _ in charts for row in rows) / 10))
    system_font = Path("/System/Library/Fonts/STHeiti Medium.ttc")
    font_path = args.font or (system_font if system_font.is_file() else None)
    font = FontProperties(fname=str(font_path)) if font_path else FontProperties(
        family=["Noto Sans CJK SC", "Microsoft YaHei", "DejaVu Sans"])
    args.output_dir.mkdir(parents=True, exist_ok=True)
    for year, rows, destination in charts:
        render(year, rows, cutoff, limit, args.metric, font, destination)


if __name__ == "__main__":
    main()
