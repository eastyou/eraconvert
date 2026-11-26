# eraconvert

[![CI](https://github.com/eastyou/eraconvert/actions/workflows/ci.yml/badge.svg)](https://github.com/eastyou/eraconvert/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.9%2B-brightgreen.svg)](pyproject.toml)

## 简介

面向初中历史课教学的公元纪年换算工具。仓库名、包名与命令名统一为 `eraconvert`，
可以完成年份与世纪年代的互查、距今计算，并生成可打印的年代尺、A4 练习纸与演示页。
全部使用 Python 标准库，零第三方依赖，只做规则换算与排版，不涉及具体历史事件。

## 特性

- `century`：年份换算世纪与年代，支持公元前年份与「世纪初」。
- `range`：世纪年代反查年份范围，支持 `--bc` 与公元前负数年份。
- `ago`：计算距参照年份的年数，跨公元时按「无公元 0 年」规则减 1，未来年份报错。
- `scale`：生成该年份所在世纪的年代尺 SVG 页面，标出年份位置与世纪刻度。
- `sheet`：生成 A4 练习纸，四类题型按固定次序交替，可用 `--answers` 附答案页。
- `demo`：生成规则卡片、年代尺示例与换算示例表的演示页。
- 所有外部输入都校验类型与范围，非法输入返回退出码 2 并在 stderr 打印「错误：…」。
- HTML/SVG 由字符串拼接生成，文本统一经过 `html.escape`，不依赖 XML 解析库。

## 换算规则

1. 公元元年是 1 年，不存在公元 0 年。公元前年份用负数表示，`-221` 即公元前 221 年。
2. 世纪 = `(|年份| - 1) // 100 + 1`。例如 1997 年：(1997 - 1) // 100 = 19，加 1 得 20 世纪；
   -221 年：(221 - 1) // 100 = 2，加 1 得公元前 3 世纪。
3. 年代按年份后两位的十位归组：1997 年末两位 97，十位是 9，属于 90 年代；
   末两位为 00–09 的年份读作「世纪初」，例如 2000 年读作「20 世纪初」。
4. 世纪 `c` 覆盖 `|年份|` 从 `(c - 1) * 100 + 1` 到 `c * 100`，例如 20 世纪为 1901–2000 年。
5. `range --decade 0` 给出该世纪开头的连续 9 年，例如 20 世纪为 1901–1909 年：
   1900 年属于 19 世纪，世纪初在世纪内部只剩末两位 01–09 这 9 个年份。
6. 末两位为 00 的年份（如 2000 年）是所在世纪的最后一年，但按第 3 条仍读作「20 世纪初」；
   它不重复计入第 5 条的连续 9 年段，避免把 100 年误当成一个年代。
7. 距今计算：同在公元后使用 `参照年份 - 年份`；跨越公元前使用 `参照年份 + |年份| - 1`，
   减 1 是因为没有公元 0 年。例如公元前 221 年到 2026 年：2026 + 221 - 1 = 2246 年。
8. 年份晚于 `--as-of` 时属于未来年份，不计算距今，直接报错。

## 安装

要求 Python 3.9 及以上。代码兼容 3.9 语法，不使用 `X | None`、`match`、海象运算符或
`list[str]` 等内置泛型，类型注解统一使用 `typing.Optional/List/Dict/Tuple/Sequence`。

零第三方依赖，可以直接运行模块：

```bash
python3 -m eraconvert --help
```

如需命令别名，可在仓库根目录安装：

```bash
python3 -m pip install .
eraconvert --help
```

## 使用

### 年份换算世纪年代

```bash
python3 -m eraconvert century --year 1997
```

```text
20 世纪 90 年代
```

```bash
python3 -m eraconvert century --year 2000
```

```text
20 世纪初
```

```bash
python3 -m eraconvert century --year -221
```

```text
公元前 3 世纪 20 年代
```

### 世纪年代反查年份范围

```bash
python3 -m eraconvert range --century 20 --decade 90
```

```text
1990–1999
```

```bash
python3 -m eraconvert range --century 3 --decade 20 --bc
```

```text
公元前 229–220 年
```

```bash
python3 -m eraconvert range --century 20 --decade 0
```

```text
1901–1909
```

### 计算距今

```bash
python3 -m eraconvert ago --year -221 --as-of 2026
```

```text
距今 2246 年
```

```bash
python3 -m eraconvert ago --year 1997
```

```text
距今 29 年
```

### 生成年代尺

```bash
python3 -m eraconvert scale --year 1997 -o scale.html
```

```text
年代尺已生成：scale.html（20 世纪 90 年代）
```

生成的 `scale.html` 内嵌一段 SVG：横轴为该世纪的 100 年，每 10 年一个刻度，
红色竖线与圆点标出目标年份，并在两端标注世纪起点与世纪终点。

### 生成练习纸

```bash
python3 -m eraconvert sheet --count 8 --seed 1 --answers -o sheet.html
```

```text
练习纸已生成：sheet.html（8 题，seed=1，含答案）
```

生成的 `sheet.html` 使用 A4 页面样式，四类题型按「年份转世纪年代、世纪年代转年份范围、
距今计算、年代尺定位」循环出题；不加 `--answers` 时不输出答案页。

### 生成演示页

```bash
python3 -m eraconvert demo -o demo.html
```

```text
演示页已生成：demo.html
```

`demo.html` 包含规则卡片、1997 年与公元前 221 年两张年代尺、换算示例表与易错点提示。

### 非法输入

```bash
python3 -m eraconvert century --year 0
```

```text
错误：不存在公元 0 年，年份必须为非零整数（-3000..3000）
```

错误信息写入 stderr，退出码为 2；成功时退出码为 0。

### 参数

| 参数 | 适用子命令 | 合法范围 | 说明 |
| --- | --- | --- | --- |
| `--year` | `century`、`ago`、`scale` | -3000..3000 的非零整数 | 0 会在校验时报错；负数表示公元前 |
| `--as-of` | `ago` | 1..3000 | 参照年份，默认 2026 |
| `--century` | `range` | 1..30 | 30 世纪覆盖 2901–3000 年或公元前 3000–2901 年 |
| `--decade` | `range` | 0、10、20、30、40、50、60、70、80、90 | 其他值报错 |
| `--bc` | `range` | 开关 | 加上后按公元前处理 |
| `--count` | `sheet` | 1..50 | 题目数量，默认 8 |
| `--seed` | `sheet` | 0..2147483647 | 随机种子，默认 1；同一 seed 结果完全一致 |
| `-o`、`--output` | `scale`、`sheet`、`demo` | 非空路径 | 输出文件路径，写入失败返回 2 |
| `--answers` | `sheet` | 开关 | 追加参考答案页 |

### 退出码

| 退出码 | 含义 |
| --- | --- |
| 0 | 命令执行成功 |
| 2 | 输入非法、参数缺失、写入文件失败，错误信息在 stderr 且以「错误：」开头 |

## 作为库使用

```python
from eraconvert import (
    century_of,
    decade_of,
    describe,
    year_range,
    years_ago,
    make_questions,
    render_sheet,
)

print(century_of(1997))          # 20
print(decade_of(1997))           # 90
print(describe(-221))            # (3, 20, 'BC')
print(year_range(3, 20, True))   # (-229, -220)
print(years_ago(-221, 2026))     # 2246

questions = make_questions(4, 1)
html_text = render_sheet(questions, answers=True)
```

主要导出 API：

- `century_of(year: int) -> int`
- `decade_of(year: int) -> int`
- `describe(year: int) -> Tuple[int, int, str]`，返回世纪、年代起点与 `BC`/`AD`
- `year_range(century: int, decade: int, bc: bool) -> Tuple[int, int]`，返回 (较早年份, 较晚年份)
- `years_ago(year: int, as_of: int) -> int`
- `make_questions(count: int, seed: int) -> List[Question]`
- `render_sheet(questions: Sequence[Question], answers: bool = False) -> str`
- `render_scale(year: int) -> str`
- `render_demo() -> str`

所有输入都会经过 `core.py` 的校验：布尔值、小数、NaN、Inf、空串与非数字文本都会被拒绝，
错误统一抛出带中文说明的 `ValueError`。

## 开发与测试

```bash
/usr/bin/python3 -m unittest discover -s tests -v
```

```text
----------------------------------------------------------------------
Ran 188 tests in 0.047s

OK
```

```bash
python3 -m unittest discover -s tests -v
```

```text
----------------------------------------------------------------------
Ran 188 tests in 0.031s

OK
```

共 188 个测试方法，覆盖六个子命令、公元前与公元边界（1 年、100 年、2000 年、-221 年）、
`main` 返回 2 且 stderr 含「错误：」、SVG 可被 `html.parser` 解析、seed 可复现、
HTML 转义与写入失败等场景。测试产物全部写入 `tempfile` 创建的临时目录，不留在仓库。
CI 在 Python 3.9 至 3.13 上运行同一套测试并冒烟 `python -m eraconvert --help`。

## License

[MIT](LICENSE) © 2026 eastyou
