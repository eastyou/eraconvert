# -*- coding: utf-8 -*-
"""eraconvert 的纪年换算规则、输入校验与文本格式化。

纪年规则（与 README 一致）：
1. 公元元年是 1 年，不存在公元 0 年；公元前年份用负数表示，如 -221 表示公元前 221 年。
2. 世纪 = (|年份| - 1) 整除 100 再加 1。
3. 年代按年份后两位的十位归组，末两位为 00–09 的年份称「世纪初」。

本模块只依赖 Python 标准库，所有对外函数都校验参数，
非法输入统一抛出带中文说明的 ValueError。
"""

import math
from typing import Dict, Tuple

__all__ = [
    "MIN_YEAR",
    "MAX_YEAR",
    "MIN_AS_OF",
    "MAX_AS_OF",
    "MIN_CENTURY",
    "MAX_CENTURY",
    "DECADES",
    "MIN_COUNT",
    "MAX_COUNT",
    "MAX_SEED",
    "DEFAULT_AS_OF",
    "DECADE_LABELS",
    "parse_int",
    "validate_year",
    "validate_as_of",
    "validate_century",
    "validate_decade",
    "validate_bc",
    "validate_count",
    "validate_seed",
    "century_of",
    "decade_of",
    "describe",
    "century_span",
    "year_range",
    "years_ago",
    "era_label",
    "format_year",
    "describe_text",
    "range_text",
    "years_ago_text",
    "write_text",
]

# 输入范围常量：与 README 的参数表保持一致。
MIN_YEAR = -3000
MAX_YEAR = 3000
MIN_AS_OF = 1
MAX_AS_OF = 3000
MIN_CENTURY = 1
MAX_CENTURY = 30
DECADES: Tuple[int, ...] = (0, 10, 20, 30, 40, 50, 60, 70, 80, 90)
MIN_COUNT = 1
MAX_COUNT = 50
MAX_SEED = 2 ** 31 - 1
DEFAULT_AS_OF = 2026

DECADE_LABELS: Dict[int, str] = {
    0: "世纪初",
    10: "10 年代",
    20: "20 年代",
    30: "30 年代",
    40: "40 年代",
    50: "50 年代",
    60: "60 年代",
    70: "70 年代",
    80: "80 年代",
    90: "90 年代",
}


def parse_int(value: object, name: str) -> int:
    """把外部输入转成整数；小数、bool、NaN、Inf 与空串一律拒绝。"""
    if isinstance(value, bool):
        raise ValueError("%s必须是整数，不能是布尔值" % name)
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError("%s必须是有限数值" % name)
        if value != int(value):
            raise ValueError("%s必须是整数，收到 %r" % (name, value))
        return int(value)
    if isinstance(value, str):
        text = value.strip()
        if not text:
            raise ValueError("%s不能为空" % name)
        try:
            return int(text, 10)
        except ValueError:
            raise ValueError("%s必须是整数，收到 %r" % (name, value))
    raise ValueError("%s必须是整数" % name)


def validate_year(value: object) -> int:
    """年份校验：-3000..3000 的非零整数，负数表示公元前。"""
    year = parse_int(value, "年份")
    if year == 0:
        raise ValueError("不存在公元 0 年，年份必须为非零整数（-3000..3000）")
    if year < MIN_YEAR or year > MAX_YEAR:
        raise ValueError("年份必须在 -3000..3000 之间且不能为 0，收到 %d" % year)
    return year


def validate_as_of(value: object) -> int:
    """参照年份校验：1..3000 的整数。"""
    as_of = parse_int(value, "参照年份")
    if as_of < MIN_AS_OF or as_of > MAX_AS_OF:
        raise ValueError("参照年份必须在 1..3000 之间，收到 %d" % as_of)
    return as_of


def validate_century(value: object) -> int:
    """世纪校验：1..30 的整数。"""
    century = parse_int(value, "世纪")
    if century < MIN_CENTURY or century > MAX_CENTURY:
        raise ValueError("世纪必须在 1..30 之间，收到 %d" % century)
    return century


def validate_decade(value: object) -> int:
    """年代起点校验：只能是 0、10、20 … 90。"""
    decade = parse_int(value, "年代")
    if decade not in DECADES:
        raise ValueError("年代必须是 0、10、20 … 90 之一，收到 %d" % decade)
    return decade


def validate_bc(value: object) -> bool:
    """公元前后标志校验：必须是布尔值。"""
    if not isinstance(value, bool):
        raise ValueError("公元前标志必须是布尔值，收到 %r" % (value,))
    return value


def validate_count(value: object) -> int:
    """题目数量校验：1..50 的整数。"""
    count = parse_int(value, "题目数量")
    if count < MIN_COUNT or count > MAX_COUNT:
        raise ValueError("题目数量必须在 1..50 之间，收到 %d" % count)
    return count


def validate_seed(value: object) -> int:
    """随机种子校验：0..2**31-1 的整数。"""
    seed = parse_int(value, "seed")
    if seed < 0 or seed > MAX_SEED:
        raise ValueError("seed 必须在 0..2147483647 之间，收到 %d" % seed)
    return seed


def century_of(year: int) -> int:
    """年份所属世纪：(|year| - 1) 整除 100 再加 1。"""
    value = validate_year(year)
    return (abs(value) - 1) // 100 + 1


def decade_of(year: int) -> int:
    """年份所属年代的起点：末两位的十位乘以 10，0 表示「世纪初」。"""
    value = validate_year(year)
    return (abs(value) % 100) // 10 * 10


def describe(year: int) -> Tuple[int, int, str]:
    """返回 (世纪, 年代起点, 'BC' 或 'AD')。"""
    value = validate_year(year)
    era = "BC" if value < 0 else "AD"
    return century_of(value), decade_of(value), era


def century_span(century: int, bc: bool) -> Tuple[int, int]:
    """返回某世纪的 (较早年份, 较晚年份)；公元前返回负数。"""
    number = validate_century(century)
    flag = validate_bc(bc)
    base = (number - 1) * 100
    if flag:
        return (-(base + 100), -(base + 1))
    return (base + 1, base + 100)


def year_range(century: int, decade: int, bc: bool) -> Tuple[int, int]:
    """返回某世纪某年代的 (较早年份, 较晚年份)。

    年代末两位为 00–09 时称「世纪初」，在世纪内部只占前 9 年
    （如 20 世纪 0 年代为 1901–1909 年）；其他年代各占 10 年。
    公元前以负数返回，如 公元前 3 世纪 20 年代返回 (-229, -220)。
    """
    number = validate_century(century)
    start = validate_decade(decade)
    flag = validate_bc(bc)
    base = (number - 1) * 100
    if start == 0:
        first_abs = base + 1
        last_abs = base + 9
    else:
        first_abs = base + start
        last_abs = first_abs + 9
    if flag:
        return (-last_abs, -first_abs)
    return (first_abs, last_abs)


def years_ago(year: int, as_of: int) -> int:
    """计算年份距参照年份的年数；跨公元用 as_of + |year| - 1。"""
    value = validate_year(year)
    reference = validate_as_of(as_of)
    if value > reference:
        raise ValueError(
            "年份 %d 晚于参照年份 %d，属于未来年份，无法计算距今" % (value, reference)
        )
    if value > 0:
        return reference - value
    return reference + (-value) - 1


def era_label(year: int) -> str:
    """返回年份的纪年标签：'BC' 或 'AD'。"""
    return describe(year)[2]


def format_year(year: int) -> str:
    """把年份格式化为中文，如 -221 输出「公元前 221 年」。"""
    value = validate_year(year)
    if value < 0:
        return "公元前 %d 年" % abs(value)
    return "%d 年" % value


def describe_text(year: int) -> str:
    """把年份格式化为「20 世纪 90 年代」「20 世纪初」「公元前 3 世纪 20 年代」。"""
    century, decade, era = describe(year)
    if decade == 0:
        body = "%d 世纪初" % century
    else:
        body = "%d 世纪 %d 年代" % (century, decade)
    if era == "BC":
        return "公元前 %s" % body
    return body


def range_text(earlier: int, later: int) -> str:
    """把年份范围格式化为「1990–1999」或「公元前 229–220 年」。"""
    first = validate_year(earlier)
    second = validate_year(later)
    if first > second:
        raise ValueError(
            "年份范围的起始年份不能晚于结束年份，收到 %d 与 %d" % (first, second)
        )
    if first < 0 and second < 0:
        return "公元前 %d–%d 年" % (abs(first), abs(second))
    if first > 0 and second > 0:
        return "%d–%d" % (first, second)
    return "%s–%s" % (format_year(first), format_year(second))


def years_ago_text(year: int, as_of: int) -> str:
    """把距今结果格式化为「距今 2246 年」。"""
    return "距今 %d 年" % years_ago(year, as_of)


def write_text(path: str, content: str) -> None:
    """以 UTF-8 写文件；任何 OSError 转成中文 ValueError。"""
    if not isinstance(path, str):
        raise ValueError("输出路径必须是文本")
    if not path.strip():
        raise ValueError("输出路径不能为空")
    try:
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(content)
    except OSError as exc:
        raise ValueError("写入文件失败：%s（%s）" % (path, exc))
