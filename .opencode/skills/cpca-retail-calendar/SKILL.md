---
name: cpca-retail-calendar
description: 用 CPCA 正式数据生成年度乘用车或新能源乘用车零售日历热力图。适用于展示报告期销量、日期覆盖和跨年对比。
---

从 CPCA 项目根目录运行：

```sh
python3 .opencode/skills/cpca-retail-calendar/scripts/render_calendar.py 2025 2026 --metric nev
```

年份可传一个或多个。默认 `--metric passenger` 为乘用车总零售，`nev` 为新能源乘用车零售。使用已安装 Matplotlib 的 Python。macOS 默认使用系统黑体，其他环境可用 `--font` 指定支持中文的字体文件。

脚本默认只读父仓库的 `exports/cpca/briefing.v1.json`，每个年份输出一张 PNG 到 CPCA 的 `reports/`。可用 `--source` 和 `--output-dir` 指定其他位置。输出已存在时保留原图，明确需要重绘时加 `--overwrite`。

使用每期 `sections.week` 的实际起止日及区间零售总量（万辆）。一行一个月，一列一个日历日。色带跨过整个报告区间，同次运行生成的年份共用从零开始的线性色标。有效日期中的空白表示缺少区间数据，最新截止日之后标为尚无报告。遇到跨月或跨年区间时分段绘制，区间总量只标一次，保留完整区间的颜色。最终提供图片路径、色标范围和覆盖天数。
