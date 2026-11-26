# -*- coding: utf-8 -*-
"""eraconvert 的练习纸、年代尺与演示页生成。

HTML 与 SVG 全部用字符串拼接，所有文本都经过 html.escape，
不依赖 XML 解析库，保证在没有可用 XML 扩展模块的环境里也能正常工作。
"""

import html
import random
from dataclasses import dataclass, field
from typing import List, Sequence, Tuple

from .core import (
    DECADE_LABELS,
    DECADES,
    DEFAULT_AS_OF,
    century_span,
    describe,
    describe_text,
    format_year,
    range_text,
    validate_count,
    validate_seed,
    validate_year,
    year_range,
    years_ago,
)

__all__ = ["Question", "make_questions", "render_sheet", "render_scale", "render_demo"]

KINDS: Tuple[str, ...] = ("century", "range", "ago", "scale")

_SHEET_STYLE = """
@page { size: A4; margin: 16mm; }
body { font-family: "Songti SC", "SimSun", "Noto Serif CJK SC", serif;
       color: #1f2328; margin: 0 auto; max-width: 178mm; padding: 6mm;
       line-height: 1.75; background: #ffffff; }
h1 { font-size: 19pt; text-align: center; margin: 0 0 3mm; letter-spacing: 1px; }
h2 { font-size: 14pt; margin: 6mm 0 3mm; border-left: 4px solid #8a6d3b;
     padding-left: 3mm; }
.meta { text-align: center; color: #57606a; font-size: 9pt; margin-bottom: 5mm; }
.note { font-size: 9pt; color: #8c4b00; border-left: 3px solid #d9a441;
        padding-left: 3mm; margin: 0 0 5mm; }
.info { font-size: 10pt; color: #57606a; margin: 0 0 4mm; }
ol.questions { font-size: 11pt; padding-left: 8mm; margin: 0; }
ol.questions > li { margin-bottom: 6mm; page-break-inside: avoid; }
.blank { display: block; border-bottom: 1px solid #bfbfbf; height: 9mm;
         margin-top: 1mm; }
.scale-figure { margin: 2mm 0 0; }
.scale-figure svg { max-width: 100%; height: auto; display: block; }
.answers { page-break-before: always; }
ol.answers-list > li { margin-bottom: 4mm; }
.answer-text { color: #0b6e4f; }
.detail { color: #57606a; font-size: 9pt; }
"""

_DEMO_STYLE = """
body { font-family: "PingFang SC", "Microsoft YaHei", "Noto Sans CJK SC", sans-serif;
       color: #1f2328; margin: 0; padding: 10mm; background: #f5f2ea; }
main { max-width: 960px; margin: 0 auto; }
h1 { font-size: 22pt; margin: 0 0 2mm; }
h2 { font-size: 14pt; margin: 8mm 0 3mm; border-left: 4px solid #8a6d3b;
     padding-left: 3mm; }
.sub { color: #57606a; font-size: 10pt; margin: 0 0 6mm; }
.note { font-size: 10pt; color: #8c4b00; background: #fff8e6;
        border-left: 3px solid #d9a441; padding: 3mm 4mm; margin: 0 0 6mm; }
.cards { display: flex; flex-wrap: wrap; gap: 4mm; }
.card { flex: 1 1 260px; background: #ffffff; border: 1px solid #d8dee4;
        border-radius: 6px; padding: 4mm; }
.card h3 { margin: 0 0 2mm; font-size: 12pt; color: #8a6d3b; }
.card p { margin: 0 0 1mm; font-size: 10pt; }
.scale-box { background: #ffffff; border: 1px solid #d8dee4; border-radius: 6px;
             padding: 3mm; margin: 0 0 4mm; }
.scale-box svg { max-width: 100%; height: auto; display: block; }
figcaption { color: #57606a; font-size: 9pt; margin-top: 2mm; }
table { width: 100%; border-collapse: collapse; background: #ffffff;
        font-size: 10pt; }
th, td { border: 1px solid #d8dee4; padding: 2mm 3mm; text-align: left; }
th { background: #f3eee2; font-weight: 600; }
footer { margin-top: 8mm; color: #57606a; font-size: 9pt; }
"""


@dataclass
class Question:
    """一道练习题的题干、答案、解析与可选的年代尺图。"""

    kind: str
    prompt: str
    answer: str
    detail: str
    figure: str = field(default="")


def _century_text(century: int, decade: int, bc: bool) -> str:
    """把「世纪 + 年代 + 公元前标志」拼成中文。"""
    if decade == 0:
        body = "%d 世纪初" % century
    else:
        body = "%d 世纪 %d 年代" % (century, decade)
    if bc:
        return "公元前 %s" % body
    return body


def _century_only_text(century: int, bc: bool) -> str:
    """只拼世纪，不带年代，如「20 世纪」「公元前 3 世纪」。"""
    if bc:
        return "公元前 %d 世纪" % century
    return "%d 世纪" % century


def _pick_year(rng: random.Random) -> int:
    """随机取一个 -3000..3000 范围内的非零年份。"""
    sign = 1 if rng.randrange(2) == 0 else -1
    return sign * rng.randint(1, 3000)


def _century_question(rng: random.Random) -> Question:
    year = _pick_year(rng)
    century, decade, era = describe(year)
    abs_year = abs(year)
    last_two = abs_year % 100
    if decade == 0:
        decade_detail = "末两位 %02d 落在 00–09 之间，称「世纪初」" % last_two
    else:
        decade_detail = (
            "末两位 %02d 的十位是 %d，所以是 %d 年代" % (last_two, decade // 10, decade)
        )
    era_detail = "年份为负数，读作公元前。" if era == "BC" else "年份为正数，读作公元后。"
    prompt = "%s属于哪个世纪、哪个年代？" % format_year(year)
    answer = describe_text(year)
    detail = (
        "%d 年：先取绝对值 %d；( %d - 1 ) ÷ 100 的商为 %d，余数为 %d，商加 1 得 %d 世纪；%s。%s"
        % (
            year,
            abs_year,
            abs_year,
            (abs_year - 1) // 100,
            (abs_year - 1) % 100,
            century,
            decade_detail,
            era_detail,
        )
    )
    return Question("century", prompt, answer, detail)


def _range_question(rng: random.Random) -> Question:
    century = rng.randint(1, 30)
    decade = DECADES[rng.randrange(len(DECADES))]
    bc = rng.randrange(2) == 1
    first, last = year_range(century, decade, bc)
    span_first, span_last = century_span(century, bc)
    label = _century_text(century, decade, bc)
    prompt = "「%s」对应的年份范围是什么？" % label
    answer = range_text(first, last)
    detail = "「%s」的年份范围是 %s；其中「%s」对应 %s。" % (
        _century_only_text(century, bc),
        range_text(span_first, span_last),
        label,
        answer,
    )
    if decade == 0:
        detail += " 世纪初只占世纪开头的 9 年，因为公元没有 0 年。"
    return Question("range", prompt, answer, detail)


def _ago_question(rng: random.Random) -> Question:
    as_of = rng.randint(1500, 3000)
    if rng.randrange(2) == 0:
        year = -rng.randint(1, 3000)
    else:
        year = rng.randint(1, as_of)
    value = years_ago(year, as_of)
    prompt = "以 %d 年为参照，%s距今多少年？" % (as_of, format_year(year))
    answer = "距今 %d 年" % value
    if year < 0:
        detail = "跨公元计算：%d + %d - 1 = %d（没有公元 0 年，所以要减 1）。" % (
            as_of,
            abs(year),
            value,
        )
    else:
        detail = "同在公元后：%d - %d = %d。" % (as_of, year, value)
    return Question("ago", prompt, answer, detail)


def _scale_question(rng: random.Random) -> Question:
    year = _pick_year(rng)
    century, decade, era = describe(year)
    bc = era == "BC"
    first, last = year_range(century, decade, bc)
    prompt = "观察下面的年代尺，写出「%s」所在的世纪与年代段（起止年份）。" % format_year(year)
    answer = "%s，%s" % (describe_text(year), range_text(first, last))
    detail = "年代尺上每一大格为 10 年；「%s」落在「%s」这一格中。" % (
        format_year(year),
        range_text(first, last),
    )
    return Question("scale", prompt, answer, detail, _scale_svg(year, False))


def make_questions(count: int, seed: int) -> List[Question]:
    """按固定次序混合四类题目，同一 seed 结果完全一致。"""
    total = validate_count(count)
    random_seed = validate_seed(seed)
    rng = random.Random(random_seed)
    questions: List[Question] = []
    for index in range(total):
        kind = KINDS[index % len(KINDS)]
        if kind == "century":
            questions.append(_century_question(rng))
        elif kind == "range":
            questions.append(_range_question(rng))
        elif kind == "ago":
            questions.append(_ago_question(rng))
        else:
            questions.append(_scale_question(rng))
    return questions


def _scale_svg(year: int, show_marker: bool = True) -> str:
    """生成年代尺 SVG；show_marker 为假时不画出目标年份的红色标记。"""
    value = validate_year(year)
    century, _, era = describe(value)
    bc = era == "BC"
    base = (century - 1) * 100
    first_abs = base + 1
    last_abs = base + 100
    left = 40.0
    right = 860.0
    axis_y = 120.0
    span = last_abs - first_abs
    ratio = (right - left) / span

    def x_of(abs_year: int) -> float:
        return left + (abs_year - first_abs) * ratio

    title = "%s%d 世纪年代尺" % ("公元前 " if bc else "", century)
    subtitle = "本世纪范围：%s；每一大格为 10 年" % range_text(
        *century_span(century, bc)
    )
    aria = "%s，范围 %s" % (title, range_text(*century_span(century, bc)))

    parts: List[str] = []
    parts.append(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 250" '
        'width="900" height="250" role="img" aria-label="%s">'
        % html.escape(aria, quote=True)
    )
    parts.append("<title>%s</title>" % html.escape(title, quote=True))
    parts.append("<desc>%s</desc>" % html.escape(subtitle, quote=True))
    parts.append(
        '<rect x="0" y="0" width="900" height="250" fill="#ffffff" '
        'stroke="#e3e0d8" stroke-width="1"/>'
    )
    parts.append(
        '<text x="450" y="30" text-anchor="middle" font-size="17" fill="#1f2328">%s</text>'
        % html.escape(title, quote=True)
    )
    parts.append(
        '<text x="450" y="50" text-anchor="middle" font-size="11" fill="#57606a">%s</text>'
        % html.escape(subtitle, quote=True)
    )
    parts.append(
        '<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="#1f2328" '
        'stroke-width="2"/>' % (left, axis_y, right, axis_y)
    )

    ticks: List[int] = [first_abs]
    for step in range(1, 10):
        ticks.append(base + step * 10)
    ticks.append(last_abs)
    for index, tick in enumerate(ticks):
        x_pos = x_of(tick)
        parts.append(
            '<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="#1f2328" '
            'stroke-width="1"/>' % (x_pos, axis_y - 9.0, x_pos, axis_y + 9.0)
        )
        parts.append(
            '<text x="%.1f" y="%.1f" text-anchor="middle" font-size="11" '
            'fill="#1f2328">%s</text>'
            % (x_pos, axis_y + 26.0, html.escape(str(tick), quote=True))
        )
        if index == 0:
            parts.append(
                '<text x="%.1f" y="%.1f" text-anchor="middle" font-size="9" '
                'fill="#8a6d3b">%s</text>'
                % (x_pos, axis_y + 42.0, html.escape("世纪起点", quote=True))
            )
        elif index == len(ticks) - 1:
            parts.append(
                '<text x="%.1f" y="%.1f" text-anchor="middle" font-size="9" '
                'fill="#8a6d3b">%s</text>'
                % (x_pos, axis_y + 42.0, html.escape("世纪终点", quote=True))
            )

    if show_marker:
        marker_x = x_of(abs(value))
        label_x = marker_x
        if label_x < 100.0:
            label_x = 100.0
        if label_x > 800.0:
            label_x = 800.0
        parts.append(
            '<line x1="%.1f" y1="70" x2="%.1f" y2="%.1f" stroke="#c0392b" '
            'stroke-width="2"/>' % (marker_x, marker_x, axis_y + 16.0)
        )
        parts.append(
            '<circle cx="%.1f" cy="%.1f" r="5" fill="#c0392b"/>' % (marker_x, axis_y)
        )
        parts.append(
            '<text x="%.1f" y="64" text-anchor="middle" font-size="12" '
            'fill="#c0392b">%s</text>'
            % (label_x, html.escape(format_year(value), quote=True))
        )
        parts.append(
            '<line x1="%.1f" y1="64" x2="%.1f" y2="70" stroke="#c0392b" '
            'stroke-width="1"/>' % (label_x, marker_x)
        )

    caption = (
        "公元前：数字越大，年代越早" if bc else "公元后：数字越大，年代越晚"
    )
    parts.append(
        '<text x="%.1f" y="196" text-anchor="start" font-size="10" '
        'fill="#57606a">%s</text>' % (left, html.escape(caption, quote=True))
    )
    parts.append(
        '<text x="%.1f" y="222" text-anchor="middle" font-size="10" '
        'fill="#57606a">%s</text>'
        % (
            450.0,
            html.escape(
                "规则：世纪 = (|年份| - 1) ÷ 100 取整 + 1；"
                "末两位 00–09 称「世纪初」",
                quote=True,
            ),
        )
    )
    parts.append("</svg>")
    return "".join(parts)


def render_sheet(questions: Sequence[Question], answers: bool = False) -> str:
    """把题目渲染成 A4 练习纸；answers 为真时追加答案页。"""
    items = list(questions)
    if len(items) == 0:
        raise ValueError("题目列表不能为空")
    for index, item in enumerate(items):
        if not isinstance(item, Question):
            raise ValueError("第 %d 道题不是 Question 对象" % (index + 1))

    parts: List[str] = []
    parts.append("<!DOCTYPE html>")
    parts.append('<html lang="zh-CN">')
    parts.append("<head>")
    parts.append('<meta charset="utf-8">')
    parts.append('<meta name="viewport" content="width=device-width, initial-scale=1">')
    parts.append("<title>公元纪年换算练习纸</title>")
    parts.append("<style>%s</style>" % _SHEET_STYLE)
    parts.append("</head>")
    parts.append("<body>")
    parts.append("<h1>公元纪年换算练习纸</h1>")
    parts.append('<p class="meta">共 %d 题 · 公元元年为 1 年，没有公元 0 年</p>' % len(items))
    parts.append(
        '<p class="note">换算规则：世纪 = (|年份| - 1) ÷ 100 取整 + 1；'
        "年代看年份后两位的十位，00–09 年称「世纪初」；"
        "公元前年份用负数表示，跨公元计算距今要减 1。</p>"
    )
    parts.append('<p class="info">姓名：__________　班级：__________　日期：__________</p>')
    parts.append("<h2>题目</h2>")
    parts.append('<ol class="questions">')
    for item in items:
        parts.append("<li>")
        parts.append("<p>%s</p>" % html.escape(item.prompt, quote=True))
        if item.figure:
            parts.append('<div class="scale-figure">%s</div>' % item.figure)
        parts.append('<span class="blank"></span>')
        parts.append("</li>")
    parts.append("</ol>")

    if answers:
        parts.append('<section class="answers">')
        parts.append("<h2>参考答案</h2>")
        parts.append('<ol class="answers-list">')
        for item in items:
            parts.append("<li>")
            parts.append(
                '<p class="answer-text">%s</p>' % html.escape(item.answer, quote=True)
            )
            parts.append('<p class="detail">%s</p>' % html.escape(item.detail, quote=True))
            parts.append("</li>")
        parts.append("</ol>")
        parts.append(
            '<p class="detail">同一随机种子生成的题目与答案完全一致；'
            "答案只按本页给出的换算规则判定。</p>"
        )
        parts.append("</section>")

    parts.append("</body>")
    parts.append("</html>")
    return "\n".join(parts)


def render_scale(year: int) -> str:
    """生成某一年的年代尺页面（内嵌 SVG），标出年份位置与世纪刻度。"""
    value = validate_year(year)
    century, _, era = describe(value)
    bc = era == "BC"
    title = "%s%d 世纪年代尺" % ("公元前 " if bc else "", century)
    parts: List[str] = []
    parts.append("<!DOCTYPE html>")
    parts.append('<html lang="zh-CN">')
    parts.append("<head>")
    parts.append('<meta charset="utf-8">')
    parts.append('<meta name="viewport" content="width=device-width, initial-scale=1">')
    parts.append("<title>%s</title>" % html.escape(title, quote=True))
    parts.append("<style>%s</style>" % _DEMO_STYLE)
    parts.append("</head>")
    parts.append("<body>")
    parts.append("<main>")
    parts.append("<h1>%s</h1>" % html.escape(title, quote=True))
    parts.append(
        '<p class="sub">%s属于 %s；本页年代尺标出了它在世纪中的位置。</p>'
        % (
            html.escape(format_year(value), quote=True),
            html.escape(describe_text(value), quote=True),
        )
    )
    parts.append('<div class="scale-box">')
    parts.append(_scale_svg(value, True))
    parts.append(
        "<figcaption>%s</figcaption>"
        % html.escape(
            "范围 %s；红色竖线标出 %s。"
            % (range_text(*century_span(century, bc)), format_year(value)),
            quote=True,
        )
    )
    parts.append("</div>")
    parts.append(
        '<p class="note">公元元年为 1 年，没有公元 0 年；'
        "所以每个世纪从末两位为 01 的年份开始，到末两位为 00 的年份结束。</p>"
    )
    parts.append("<footer>本页由 eraconvert 生成，仅用于历史课教学演示。</footer>")
    parts.append("</main>")
    parts.append("</body>")
    parts.append("</html>")
    return "\n".join(parts)


def render_demo() -> str:
    """生成演示页：换算规则卡片、年代尺示例与换算示例表。"""
    parts: List[str] = []
    parts.append("<!DOCTYPE html>")
    parts.append('<html lang="zh-CN">')
    parts.append("<head>")
    parts.append('<meta charset="utf-8">')
    parts.append('<meta name="viewport" content="width=device-width, initial-scale=1">')
    parts.append("<title>eraconvert 演示页</title>")
    parts.append("<style>%s</style>" % _DEMO_STYLE)
    parts.append("</head>")
    parts.append("<body>")
    parts.append("<main>")
    parts.append("<h1>公元纪年换算演示</h1>")
    parts.append(
        '<p class="sub">年份、世纪、年代与年代尺之间的一次性速览。'
        "本页只做规则演示，不涉及具体历史事件。</p>"
    )

    parts.append("<h2>换算规则</h2>")
    parts.append('<div class="cards">')
    cards: List[Tuple[str, List[str]]] = [
        (
            "公元与公元前",
            [
                "公元元年是 1 年，不存在公元 0 年。",
                "公元前年份用负数表示，如 -221 即公元前 221 年。",
                "从公元前 1 年进入公元 1 年，中间没有 0 年。",
            ],
        ),
        (
            "年份换算世纪",
            [
                "世纪 = (|年份| - 1) ÷ 100 取整 + 1。",
                "示例：1997 年 → (1997 - 1) ÷ 100 = 19，加 1 得 20 世纪。",
                "示例：-221 年 → (221 - 1) ÷ 100 = 2，加 1 得公元前 3 世纪。",
            ],
        ),
        (
            "年代与世纪初",
            [
                "年代看年份后两位的十位：95 年属于 90 年代。",
                "末两位为 00–09 的年份称「世纪初」。",
                "示例：2000 年属于 20 世纪初，2001 年属于 21 世纪初。",
            ],
        ),
        (
            "距今与跨公元",
            [
                "同在公元后：距今 = 参照年份 - 年份。",
                "跨越公元前：距今 = 参照年份 + |年份| - 1。",
                "示例：公元前 221 年距 2026 年 2246 年。",
            ],
        ),
    ]
    for card_title, lines in cards:
        parts.append('<div class="card">')
        parts.append("<h3>%s</h3>" % html.escape(card_title, quote=True))
        for line in lines:
            parts.append("<p>%s</p>" % html.escape(line, quote=True))
        parts.append("</div>")
    parts.append("</div>")

    parts.append("<h2>年代尺示例</h2>")
    for sample in (1997, -221):
        parts.append('<figure class="scale-box">')
        parts.append(_scale_svg(sample, True))
        parts.append(
            "<figcaption>%s：%s</figcaption>"
            % (
                html.escape(format_year(sample), quote=True),
                html.escape(describe_text(sample), quote=True),
            )
        )
        parts.append("</figure>")

    parts.append("<h2>换算示例表</h2>")
    parts.append("<table>")
    parts.append(
        "<tr><th>年份</th><th>世纪</th><th>年代</th><th>距今（参照 %d 年）</th></tr>"
        % DEFAULT_AS_OF
    )
    samples: List[int] = (1997, 2000, 100, 1, -221)
    for sample in samples:
        century, decade, era = describe(sample)
        decade_text = DECADE_LABELS[decade]
        if era == "BC":
            decade_text = "公元前 " + decade_text
        parts.append(
            "<tr><td>%s</td><td>%d 世纪</td><td>%s</td><td>%s</td></tr>"
            % (
                html.escape(format_year(sample), quote=True),
                century,
                html.escape(decade_text, quote=True),
                html.escape(
                    "距今 %d 年" % years_ago(sample, DEFAULT_AS_OF), quote=True
                ),
            )
        )
    parts.append("</table>")

    parts.append(
        '<p class="note">易错点：公元元年是 1 年而不是 0 年；'
        "世纪数按 (|年份| - 1) ÷ 100 取整再加 1，整百年份属于前一个世纪（如 2000 年属于 20 世纪）；"
        "末两位为 00 的年份是所在世纪的最后一年，但按年代规则读作「世纪初」。</p>"
    )
    parts.append("<footer>本页由 eraconvert 生成，仅用于初中历史课教学演示。</footer>")
    parts.append("</main>")
    parts.append("</body>")
    parts.append("</html>")
    return "\n".join(parts)
