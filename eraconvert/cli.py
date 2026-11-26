# -*- coding: utf-8 -*-
"""eraconvert 命令行入口。

约定：成功返回 0；输入非法或写文件失败返回 2，错误信息写入 stderr。
"""

import argparse
import sys
from typing import Optional, Sequence

from .core import (
    DECADES,
    DEFAULT_AS_OF,
    describe_text,
    range_text,
    validate_as_of,
    validate_bc,
    validate_century,
    validate_count,
    validate_decade,
    validate_seed,
    validate_year,
    write_text,
    year_range,
    years_ago_text,
)
from .sheet import make_questions, render_demo, render_scale, render_sheet

__all__ = ["main"]


def _ensure_utf8_console() -> None:
    """尽量把标准输出与标准错误切换为 UTF-8，失败时静默忽略。"""
    streams = (sys.stdout, sys.stderr)
    for stream in streams:
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is None:
            continue
        try:
            reconfigure(encoding="utf-8")
        except (ValueError, OSError):
            continue


def _add_year_argument(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--year",
        required=True,
        metavar="YEAR",
        help="年份，-3000..3000 的非零整数；负数表示公元前",
    )


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="eraconvert",
        description="公元纪年换算小工具：年份、世纪、年代、距今与年代尺（零第三方依赖）。",
        epilog="示例：eraconvert century --year 1997",
    )
    subparsers = parser.add_subparsers(dest="command", metavar="子命令")

    century_parser = subparsers.add_parser("century", help="年份换算为世纪与年代")
    _add_year_argument(century_parser)

    range_parser = subparsers.add_parser("range", help="世纪与年代换算为年份范围")
    range_parser.add_argument(
        "--century", required=True, metavar="N", help="世纪，1..30 的整数"
    )
    range_parser.add_argument(
        "--decade",
        required=True,
        metavar="N",
        help="年代起点，取值 %s"
        % "、".join(str(item) for item in DECADES),
    )
    range_parser.add_argument("--bc", action="store_true", help="按公元前处理")

    ago_parser = subparsers.add_parser("ago", help="计算某一年距今多少年")
    _add_year_argument(ago_parser)
    ago_parser.add_argument(
        "--as-of",
        default=str(DEFAULT_AS_OF),
        metavar="YEAR",
        help="参照年份，1..3000，默认 %d" % DEFAULT_AS_OF,
    )

    scale_parser = subparsers.add_parser("scale", help="生成该年份所在世纪的年代尺")
    _add_year_argument(scale_parser)
    scale_parser.add_argument("-o", "--output", required=True, metavar="PATH", help="输出 HTML 路径")

    sheet_parser = subparsers.add_parser("sheet", help="生成 A4 练习纸")
    sheet_parser.add_argument("--count", default="8", metavar="N", help="题目数量，1..50，默认 8")
    sheet_parser.add_argument(
        "--seed", default="1", metavar="N", help="随机种子，0..2147483647，默认 1"
    )
    sheet_parser.add_argument("-o", "--output", required=True, metavar="PATH", help="输出 HTML 路径")
    sheet_parser.add_argument("--answers", action="store_true", help="追加答案页")

    demo_parser = subparsers.add_parser("demo", help="生成演示页")
    demo_parser.add_argument("-o", "--output", required=True, metavar="PATH", help="输出 HTML 路径")

    return parser


def _run(args: argparse.Namespace) -> int:
    command = args.command
    if command is None:
        raise ValueError("请指定子命令，可选：century、range、ago、scale、sheet、demo")

    if command == "century":
        year = validate_year(args.year)
        print(describe_text(year))
        return 0

    if command == "range":
        century = validate_century(args.century)
        decade = validate_decade(args.decade)
        bc = validate_bc(args.bc)
        first, last = year_range(century, decade, bc)
        print(range_text(first, last))
        return 0

    if command == "ago":
        year = validate_year(args.year)
        as_of = validate_as_of(args.as_of)
        print(years_ago_text(year, as_of))
        return 0

    if command == "scale":
        year = validate_year(args.year)
        output = str(args.output)
        write_text(output, render_scale(year))
        print("年代尺已生成：%s（%s）" % (output, describe_text(year)))
        return 0

    if command == "sheet":
        count = validate_count(args.count)
        seed = validate_seed(args.seed)
        questions = make_questions(count, seed)
        content = render_sheet(questions, bool(args.answers))
        output = str(args.output)
        write_text(output, content)
        suffix = "，含答案" if args.answers else ""
        print("练习纸已生成：%s（%d 题，seed=%d%s）" % (output, len(questions), seed, suffix))
        return 0

    if command == "demo":
        output = str(args.output)
        write_text(output, render_demo())
        print("演示页已生成：%s" % output)
        return 0

    raise ValueError("未知子命令：%s" % command)


def main(argv: Optional[Sequence[str]] = None) -> int:
    """命令行主入口，返回进程退出码。"""
    _ensure_utf8_console()
    parser = _build_parser()
    args = parser.parse_args(argv)
    try:
        return _run(args)
    except (TypeError, ValueError) as exc:
        print("错误：%s" % exc, file=sys.stderr)
        return 2
