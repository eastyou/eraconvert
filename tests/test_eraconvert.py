# -*- coding: utf-8 -*-
"""eraconvert 单元测试：只用标准库 unittest，全部临时产物写入 tempfile。"""

import io
import os
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from html.parser import HTMLParser
from typing import List, Tuple

import eraconvert
from eraconvert import (
    DECADES,
    DEFAULT_AS_OF,
    Question,
    century_of,
    century_span,
    decade_of,
    describe,
    describe_text,
    era_label,
    format_year,
    make_questions,
    parse_int,
    range_text,
    render_demo,
    render_scale,
    render_sheet,
    validate_as_of,
    validate_bc,
    validate_century,
    validate_count,
    validate_decade,
    validate_seed,
    validate_year,
    write_text,
    year_range,
    years_ago,
    years_ago_text,
)
from eraconvert.cli import main


class _TagCollector(HTMLParser):
    """记录解析到的标签，用于验证 HTML/SVG 结构完整。"""

    def __init__(self) -> None:
        HTMLParser.__init__(self, convert_charrefs=True)
        self.tags: List[str] = []
        self.text_parts: List[str] = []

    def handle_starttag(self, tag: str, attrs: List[Tuple[str, str]]) -> None:
        self.tags.append(tag)

    def handle_data(self, data: str) -> None:
        self.text_parts.append(data)


def parse_tags(text: str) -> _TagCollector:
    parser = _TagCollector()
    parser.feed(text)
    parser.close()
    return parser


def run_main(argv: List[str]) -> Tuple[int, str, str]:
    out = io.StringIO()
    err = io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = main(argv)
    return code, out.getvalue(), err.getvalue()


class TestCenturyOf(unittest.TestCase):
    def test_common_year(self) -> None:
        self.assertEqual(century_of(1997), 20)

    def test_year_2000(self) -> None:
        self.assertEqual(century_of(2000), 20)

    def test_year_2001(self) -> None:
        self.assertEqual(century_of(2001), 21)

    def test_year_one(self) -> None:
        self.assertEqual(century_of(1), 1)

    def test_year_hundred(self) -> None:
        self.assertEqual(century_of(100), 1)

    def test_year_1900(self) -> None:
        self.assertEqual(century_of(1900), 19)

    def test_year_1901(self) -> None:
        self.assertEqual(century_of(1901), 20)

    def test_bc_221(self) -> None:
        self.assertEqual(century_of(-221), 3)

    def test_bc_one(self) -> None:
        self.assertEqual(century_of(-1), 1)

    def test_bc_hundred(self) -> None:
        self.assertEqual(century_of(-100), 1)

    def test_max_year(self) -> None:
        self.assertEqual(century_of(3000), 30)

    def test_min_year(self) -> None:
        self.assertEqual(century_of(-3000), 30)

    def test_accepts_numeric_string(self) -> None:
        self.assertEqual(century_of("1997"), 20)  # type: ignore[arg-type]

    def test_rejects_zero(self) -> None:
        with self.assertRaises(ValueError):
            century_of(0)

    def test_rejects_out_of_range(self) -> None:
        with self.assertRaises(ValueError):
            century_of(3001)
        with self.assertRaises(ValueError):
            century_of(-3001)

    def test_rejects_boolean(self) -> None:
        with self.assertRaises(ValueError):
            century_of(True)  # type: ignore[arg-type]

    def test_rejects_fractional(self) -> None:
        with self.assertRaises(ValueError):
            century_of(19.5)  # type: ignore[arg-type]

    def test_rejects_text(self) -> None:
        with self.assertRaises(ValueError):
            century_of("一九九七")  # type: ignore[arg-type]


class TestDecadeOf(unittest.TestCase):
    def test_nineties(self) -> None:
        self.assertEqual(decade_of(1997), 90)

    def test_year_2000_is_zero_decade(self) -> None:
        self.assertEqual(decade_of(2000), 0)

    def test_year_hundred_is_zero_decade(self) -> None:
        self.assertEqual(decade_of(100), 0)

    def test_year_1900_is_zero_decade(self) -> None:
        self.assertEqual(decade_of(1900), 0)

    def test_year_ten(self) -> None:
        self.assertEqual(decade_of(10), 10)

    def test_year_95(self) -> None:
        self.assertEqual(decade_of(95), 90)

    def test_bc_221(self) -> None:
        self.assertEqual(decade_of(-221), 20)

    def test_bc_nine(self) -> None:
        self.assertEqual(decade_of(-9), 0)

    def test_rejects_zero(self) -> None:
        with self.assertRaises(ValueError):
            decade_of(0)

    def test_rejects_out_of_range(self) -> None:
        with self.assertRaises(ValueError):
            decade_of(-3001)

    def test_rejects_boolean(self) -> None:
        with self.assertRaises(ValueError):
            decade_of(False)  # type: ignore[arg-type]


class TestDescribe(unittest.TestCase):
    def test_ad_tuple(self) -> None:
        self.assertEqual(describe(1997), (20, 90, "AD"))

    def test_bc_tuple(self) -> None:
        self.assertEqual(describe(-221), (3, 20, "BC"))

    def test_zero_decade_tuple(self) -> None:
        self.assertEqual(describe(2000), (20, 0, "AD"))

    def test_year_one_tuple(self) -> None:
        self.assertEqual(describe(1), (1, 0, "AD"))

    def test_era_label_ad(self) -> None:
        self.assertEqual(era_label(1997), "AD")

    def test_era_label_bc(self) -> None:
        self.assertEqual(era_label(-221), "BC")

    def test_rejects_zero(self) -> None:
        with self.assertRaises(ValueError):
            describe(0)

    def test_rejects_non_integer(self) -> None:
        with self.assertRaises(ValueError):
            describe("1997 年")  # type: ignore[arg-type]


class TestYearRange(unittest.TestCase):
    def test_twentieth_nineties(self) -> None:
        self.assertEqual(year_range(20, 90, False), (1990, 1999))

    def test_twentieth_century_start(self) -> None:
        self.assertEqual(year_range(20, 0, False), (1901, 1909))

    def test_bc_third_century_twenties(self) -> None:
        self.assertEqual(year_range(3, 20, True), (-229, -220))

    def test_bc_first_century_start(self) -> None:
        self.assertEqual(year_range(1, 0, True), (-9, -1))

    def test_thirtieth_century_nineties(self) -> None:
        self.assertEqual(year_range(30, 90, False), (2990, 2999))

    def test_thirtieth_century_bc_nineties(self) -> None:
        self.assertEqual(year_range(30, 90, True), (-2999, -2990))

    def test_first_century_nineties(self) -> None:
        self.assertEqual(year_range(1, 90, False), (90, 99))

    def test_range_is_ordered(self) -> None:
        for century in (1, 15, 30):
            for decade in DECADES:
                for bc in (False, True):
                    first, last = year_range(century, decade, bc)
                    self.assertLessEqual(first, last)

    def test_rejects_century_zero(self) -> None:
        with self.assertRaises(ValueError):
            year_range(0, 90, False)

    def test_rejects_century_too_large(self) -> None:
        with self.assertRaises(ValueError):
            year_range(31, 90, False)

    def test_rejects_bad_decade(self) -> None:
        for decade in (5, 95, -10, 100):
            with self.assertRaises(ValueError):
                year_range(20, decade, False)

    def test_rejects_non_boolean_bc(self) -> None:
        with self.assertRaises(ValueError):
            year_range(20, 90, 1)  # type: ignore[arg-type]

    def test_rejects_zero_year_from_range(self) -> None:
        first, last = year_range(1, 0, False)
        self.assertGreater(first, 0)
        self.assertGreater(last, 0)


class TestYearsAgo(unittest.TestCase):
    def test_bc_crossing(self) -> None:
        self.assertEqual(years_ago(-221, 2026), 2246)

    def test_same_era(self) -> None:
        self.assertEqual(years_ago(1997, 2026), 29)

    def test_same_year(self) -> None:
        self.assertEqual(years_ago(1, 1), 0)

    def test_bc_one_to_ad_one(self) -> None:
        self.assertEqual(years_ago(-1, 1), 1)

    def test_max_as_of(self) -> None:
        self.assertEqual(years_ago(-3000, 3000), 5999)

    def test_rejects_future_year(self) -> None:
        with self.assertRaises(ValueError):
            years_ago(2027, 2026)

    def test_rejects_zero_year(self) -> None:
        with self.assertRaises(ValueError):
            years_ago(0, 2026)

    def test_rejects_bad_as_of(self) -> None:
        with self.assertRaises(ValueError):
            years_ago(1997, 0)
        with self.assertRaises(ValueError):
            years_ago(1997, 3001)

    def test_rejects_non_integer_as_of(self) -> None:
        with self.assertRaises(ValueError):
            years_ago(1997, "今年")  # type: ignore[arg-type]


class TestCenturySpan(unittest.TestCase):
    def test_ad_span(self) -> None:
        self.assertEqual(century_span(20, False), (1901, 2000))

    def test_bc_span(self) -> None:
        self.assertEqual(century_span(3, True), (-300, -201))

    def test_span_covers_century(self) -> None:
        first, last = century_span(30, False)
        self.assertEqual(century_of(first), 30)
        self.assertEqual(century_of(last), 30)

    def test_rejects_bad_century(self) -> None:
        with self.assertRaises(ValueError):
            century_span(0, False)

    def test_rejects_non_boolean(self) -> None:
        with self.assertRaises(ValueError):
            century_span(5, "yes")  # type: ignore[arg-type]


class TestTextFormatting(unittest.TestCase):
    def test_describe_text_common(self) -> None:
        self.assertEqual(describe_text(1997), "20 世纪 90 年代")

    def test_describe_text_century_start(self) -> None:
        self.assertEqual(describe_text(2000), "20 世纪初")

    def test_describe_text_bc(self) -> None:
        self.assertEqual(describe_text(-221), "公元前 3 世纪 20 年代")

    def test_describe_text_bc_start(self) -> None:
        self.assertEqual(describe_text(-1), "公元前 1 世纪初")

    def test_describe_text_year_one(self) -> None:
        self.assertEqual(describe_text(1), "1 世纪初")

    def test_format_year_bc(self) -> None:
        self.assertEqual(format_year(-221), "公元前 221 年")

    def test_format_year_ad(self) -> None:
        self.assertEqual(format_year(1997), "1997 年")

    def test_range_text_ad(self) -> None:
        self.assertEqual(range_text(1990, 1999), "1990–1999")

    def test_range_text_bc(self) -> None:
        self.assertEqual(range_text(-229, -220), "公元前 229–220 年")

    def test_range_text_reversed(self) -> None:
        with self.assertRaises(ValueError):
            range_text(1999, 1990)

    def test_range_text_zero(self) -> None:
        with self.assertRaises(ValueError):
            range_text(0, 10)

    def test_years_ago_text(self) -> None:
        self.assertEqual(years_ago_text(-221, 2026), "距今 2246 年")

    def test_format_year_zero(self) -> None:
        with self.assertRaises(ValueError):
            format_year(0)


class TestValidationHelpers(unittest.TestCase):
    def test_parse_int_int(self) -> None:
        self.assertEqual(parse_int(7, "数值"), 7)

    def test_parse_int_text(self) -> None:
        self.assertEqual(parse_int(" 42 ", "数值"), 42)

    def test_parse_int_rejects_boolean(self) -> None:
        with self.assertRaises(ValueError):
            parse_int(True, "数值")

    def test_parse_int_rejects_fraction(self) -> None:
        with self.assertRaises(ValueError):
            parse_int(1.5, "数值")

    def test_parse_int_rejects_nan(self) -> None:
        with self.assertRaises(ValueError):
            parse_int(float("nan"), "数值")

    def test_parse_int_rejects_infinity(self) -> None:
        with self.assertRaises(ValueError):
            parse_int(float("inf"), "数值")

    def test_parse_int_rejects_empty(self) -> None:
        with self.assertRaises(ValueError):
            parse_int("   ", "数值")

    def test_validate_year_bounds(self) -> None:
        self.assertEqual(validate_year(-3000), -3000)
        self.assertEqual(validate_year(3000), 3000)

    def test_validate_year_zero(self) -> None:
        with self.assertRaises(ValueError):
            validate_year(0)

    def test_validate_as_of_bounds(self) -> None:
        self.assertEqual(validate_as_of(1), 1)
        self.assertEqual(validate_as_of("3000"), 3000)

    def test_validate_as_of_zero(self) -> None:
        with self.assertRaises(ValueError):
            validate_as_of(0)

    def test_validate_century_bounds(self) -> None:
        self.assertEqual(validate_century(1), 1)
        self.assertEqual(validate_century(30), 30)

    def test_validate_century_out_of_range(self) -> None:
        with self.assertRaises(ValueError):
            validate_century(31)

    def test_validate_decade_values(self) -> None:
        for decade in DECADES:
            self.assertEqual(validate_decade(decade), decade)

    def test_validate_decade_bad(self) -> None:
        with self.assertRaises(ValueError):
            validate_decade(15)

    def test_validate_bc_true_false(self) -> None:
        self.assertTrue(validate_bc(True))
        self.assertFalse(validate_bc(False))

    def test_validate_bc_rejects_int(self) -> None:
        with self.assertRaises(ValueError):
            validate_bc(0)  # type: ignore[arg-type]

    def test_validate_count_bounds(self) -> None:
        self.assertEqual(validate_count(1), 1)
        self.assertEqual(validate_count("50"), 50)

    def test_validate_count_zero(self) -> None:
        with self.assertRaises(ValueError):
            validate_count(0)

    def test_validate_count_too_large(self) -> None:
        with self.assertRaises(ValueError):
            validate_count(51)

    def test_validate_count_fractional(self) -> None:
        with self.assertRaises(ValueError):
            validate_count(2.5)

    def test_validate_count_boolean(self) -> None:
        with self.assertRaises(ValueError):
            validate_count(True)

    def test_validate_seed_bounds(self) -> None:
        self.assertEqual(validate_seed(0), 0)
        self.assertEqual(validate_seed(2 ** 31 - 1), 2 ** 31 - 1)

    def test_validate_seed_negative(self) -> None:
        with self.assertRaises(ValueError):
            validate_seed(-1)

    def test_validate_seed_too_large(self) -> None:
        with self.assertRaises(ValueError):
            validate_seed(2 ** 31)

    def test_validate_seed_fractional(self) -> None:
        with self.assertRaises(ValueError):
            validate_seed(1.5)


class TestWriteText(unittest.TestCase):
    def test_writes_utf8(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "out.txt")
            write_text(path, "公元前 221 年")
            with open(path, encoding="utf-8") as handle:
                self.assertEqual(handle.read(), "公元前 221 年")

    def test_rejects_empty_path(self) -> None:
        with self.assertRaises(ValueError):
            write_text("  ", "内容")

    def test_rejects_non_text_path(self) -> None:
        with self.assertRaises(ValueError):
            write_text(123, "内容")  # type: ignore[arg-type]

    def test_write_failure(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "missing", "out.txt")
            with self.assertRaises(ValueError):
                write_text(path, "内容")


class TestMakeQuestions(unittest.TestCase):
    def test_count_matches(self) -> None:
        self.assertEqual(len(make_questions(7, 3)), 7)

    def test_kinds_cover_four_types(self) -> None:
        kinds = [item.kind for item in make_questions(8, 1)]
        self.assertEqual(kinds, ["century", "range", "ago", "scale"] * 2)

    def test_seed_reproducible(self) -> None:
        self.assertEqual(make_questions(12, 42), make_questions(12, 42))

    def test_different_seed_differs(self) -> None:
        first = [item.prompt for item in make_questions(4, 1)]
        second = [item.prompt for item in make_questions(4, 2)]
        self.assertNotEqual(first, second)

    def test_max_count(self) -> None:
        questions = make_questions(50, 9)
        self.assertEqual(len(questions), 50)

    def test_rejects_zero_count(self) -> None:
        with self.assertRaises(ValueError):
            make_questions(0, 1)

    def test_rejects_large_count(self) -> None:
        with self.assertRaises(ValueError):
            make_questions(51, 1)

    def test_rejects_bad_seed(self) -> None:
        with self.assertRaises(ValueError):
            make_questions(4, -1)

    def test_fields_non_empty(self) -> None:
        for item in make_questions(8, 5):
            self.assertTrue(item.prompt)
            self.assertTrue(item.answer)
            self.assertTrue(item.detail)

    def test_only_scale_has_figure(self) -> None:
        for item in make_questions(8, 3):
            if item.kind == "scale":
                self.assertIn("<svg", item.figure)
            else:
                self.assertEqual(item.figure, "")

    def test_century_answer_mentions_century(self) -> None:
        for item in make_questions(4, 6):
            if item.kind == "century":
                self.assertIn("世纪", item.answer)

    def test_range_answer_contains_dash(self) -> None:
        for item in make_questions(4, 7):
            if item.kind == "range":
                self.assertIn("–", item.answer)

    def test_ago_answer_mentions_years(self) -> None:
        for item in make_questions(4, 8):
            if item.kind == "ago":
                self.assertIn("距今", item.answer)


class TestRenderSheet(unittest.TestCase):
    def setUp(self) -> None:
        self.questions = make_questions(4, 1)

    def test_document_structure(self) -> None:
        html_text = render_sheet(self.questions, False)
        self.assertTrue(html_text.startswith("<!DOCTYPE html>"))
        self.assertIn("<html", html_text)
        self.assertIn("</html>", html_text)

    def test_a4_style(self) -> None:
        html_text = render_sheet(self.questions, False)
        self.assertIn("@page", html_text)
        self.assertIn("size: A4", html_text)

    def test_answers_section_toggle(self) -> None:
        without = render_sheet(self.questions, False)
        with_answers = render_sheet(self.questions, True)
        self.assertNotIn("参考答案", without)
        self.assertIn("参考答案", with_answers)
        self.assertGreater(len(with_answers), len(without))

    def test_contains_all_prompts(self) -> None:
        html_text = render_sheet(self.questions, True)
        for item in self.questions:
            self.assertIn(item.prompt.replace("&", "&amp;"), html_text)

    def test_parseable_by_html_parser(self) -> None:
        parser = parse_tags(render_sheet(self.questions, True))
        self.assertIn("html", parser.tags)
        self.assertIn("body", parser.tags)
        self.assertIn("ol", parser.tags)
        self.assertIn("svg", parser.tags)

    def test_escapes_user_text(self) -> None:
        item = Question("century", "<script>alert(1)</script>", "a&b", '"q"')
        html_text = render_sheet([item], True)
        self.assertNotIn("<script>", html_text)
        self.assertIn("&lt;script&gt;", html_text)
        self.assertIn("a&amp;b", html_text)

    def test_empty_questions_rejected(self) -> None:
        with self.assertRaises(ValueError):
            render_sheet([], False)

    def test_non_question_rejected(self) -> None:
        with self.assertRaises(ValueError):
            render_sheet(["not a question"], False)  # type: ignore[list-item]

    def test_deterministic(self) -> None:
        self.assertEqual(
            render_sheet(self.questions, True), render_sheet(self.questions, True)
        )

    def test_mentions_no_year_zero(self) -> None:
        self.assertIn("没有公元 0 年", render_sheet(self.questions, False))


class TestRenderScale(unittest.TestCase):
    def test_document_structure(self) -> None:
        html_text = render_scale(1997)
        self.assertTrue(html_text.startswith("<!DOCTYPE html>"))
        self.assertIn("</html>", html_text)

    def test_contains_svg(self) -> None:
        self.assertIn("<svg", render_scale(1997))
        self.assertIn("</svg>", render_scale(1997))

    def test_parseable_by_html_parser(self) -> None:
        parser = parse_tags(render_scale(1997))
        self.assertIn("svg", parser.tags)
        self.assertIn("line", parser.tags)
        self.assertIn("text", parser.tags)

    def test_marks_year(self) -> None:
        self.assertIn("1997 年", render_scale(1997))

    def test_marks_century(self) -> None:
        html_text = render_scale(1997)
        self.assertIn("20 世纪年代尺", html_text)
        self.assertIn("1901", html_text)
        self.assertIn("2000", html_text)

    def test_bc_scale(self) -> None:
        html_text = render_scale(-221)
        self.assertIn("公元前 3 世纪年代尺", html_text)
        self.assertIn("公元前 221 年", html_text)

    def test_century_start_year(self) -> None:
        html_text = render_scale(1)
        self.assertIn("1 世纪年代尺", html_text)
        self.assertIn("100", html_text)

    def test_rejects_zero(self) -> None:
        with self.assertRaises(ValueError):
            render_scale(0)

    def test_deterministic(self) -> None:
        self.assertEqual(render_scale(1997), render_scale(1997))


class TestRenderDemo(unittest.TestCase):
    def test_parseable_by_html_parser(self) -> None:
        parser = parse_tags(render_demo())
        self.assertIn("html", parser.tags)
        self.assertIn("table", parser.tags)
        self.assertIn("svg", parser.tags)

    def test_contains_rules(self) -> None:
        html_text = render_demo()
        self.assertIn("公元元年是 1 年", html_text)
        self.assertIn("世纪", html_text)
        self.assertIn("世纪初", html_text)
        self.assertIn("距今", html_text)

    def test_contains_examples(self) -> None:
        html_text = render_demo()
        self.assertIn("1997", html_text)
        self.assertIn("公元前 221", html_text)
        self.assertIn("2000", html_text)

    def test_no_script(self) -> None:
        self.assertNotIn("<script", render_demo())

    def test_deterministic(self) -> None:
        self.assertEqual(render_demo(), render_demo())

    def test_mentions_teaching(self) -> None:
        self.assertIn("教学演示", render_demo())


class TestCliCentury(unittest.TestCase):
    def test_success(self) -> None:
        code, out, err = run_main(["century", "--year", "1997"])
        self.assertEqual(code, 0)
        self.assertEqual(out.strip(), "20 世纪 90 年代")
        self.assertEqual(err, "")

    def test_year_2000(self) -> None:
        code, out, _ = run_main(["century", "--year", "2000"])
        self.assertEqual(code, 0)
        self.assertEqual(out.strip(), "20 世纪初")

    def test_bc_year(self) -> None:
        code, out, _ = run_main(["century", "--year", "-221"])
        self.assertEqual(code, 0)
        self.assertEqual(out.strip(), "公元前 3 世纪 20 年代")

    def test_year_zero_returns_2(self) -> None:
        code, out, err = run_main(["century", "--year", "0"])
        self.assertEqual(code, 2)
        self.assertEqual(out, "")
        self.assertIn("错误：", err)

    def test_out_of_range_returns_2(self) -> None:
        code, _, err = run_main(["century", "--year", "3001"])
        self.assertEqual(code, 2)
        self.assertIn("错误：", err)

    def test_text_year_returns_2(self) -> None:
        code, _, err = run_main(["century", "--year", "abc"])
        self.assertEqual(code, 2)
        self.assertIn("错误：", err)

    def test_missing_year_exit_2(self) -> None:
        with self.assertRaises(SystemExit) as ctx:
            run_main(["century"])
        self.assertEqual(ctx.exception.code, 2)

    def test_help_exits_zero(self) -> None:
        with self.assertRaises(SystemExit) as ctx:
            run_main(["--help"])
        self.assertEqual(ctx.exception.code, 0)


class TestCliRange(unittest.TestCase):
    def test_success(self) -> None:
        code, out, err = run_main(
            ["range", "--century", "20", "--decade", "90"]
        )
        self.assertEqual(code, 0)
        self.assertEqual(out.strip(), "1990–1999")
        self.assertEqual(err, "")

    def test_bc_success(self) -> None:
        code, out, _ = run_main(
            ["range", "--century", "3", "--decade", "20", "--bc"]
        )
        self.assertEqual(code, 0)
        self.assertEqual(out.strip(), "公元前 229–220 年")

    def test_century_start_range(self) -> None:
        code, out, _ = run_main(
            ["range", "--century", "20", "--decade", "0"]
        )
        self.assertEqual(code, 0)
        self.assertEqual(out.strip(), "1901–1909")

    def test_bad_decade_returns_2(self) -> None:
        code, _, err = run_main(
            ["range", "--century", "20", "--decade", "15"]
        )
        self.assertEqual(code, 2)
        self.assertIn("错误：", err)

    def test_bad_century_returns_2(self) -> None:
        code, _, err = run_main(
            ["range", "--century", "31", "--decade", "90"]
        )
        self.assertEqual(code, 2)
        self.assertIn("错误：", err)

    def test_missing_decade_exit_2(self) -> None:
        with self.assertRaises(SystemExit) as ctx:
            run_main(["range", "--century", "20"])
        self.assertEqual(ctx.exception.code, 2)


class TestCliAgo(unittest.TestCase):
    def test_default_as_of(self) -> None:
        code, out, err = run_main(["ago", "--year", "-221"])
        self.assertEqual(code, 0)
        self.assertEqual(out.strip(), "距今 %d 年" % (DEFAULT_AS_OF + 221 - 1))
        self.assertEqual(err, "")

    def test_custom_as_of(self) -> None:
        code, out, _ = run_main(["ago", "--year", "-221", "--as-of", "2026"])
        self.assertEqual(code, 0)
        self.assertEqual(out.strip(), "距今 2246 年")

    def test_modern_year(self) -> None:
        code, out, _ = run_main(["ago", "--year", "1997", "--as-of", "2026"])
        self.assertEqual(code, 0)
        self.assertEqual(out.strip(), "距今 29 年")

    def test_future_year_returns_2(self) -> None:
        code, _, err = run_main(["ago", "--year", "2100", "--as-of", "2026"])
        self.assertEqual(code, 2)
        self.assertIn("错误：", err)

    def test_bad_as_of_returns_2(self) -> None:
        code, _, err = run_main(["ago", "--year", "1997", "--as-of", "0"])
        self.assertEqual(code, 2)
        self.assertIn("错误：", err)

    def test_zero_year_returns_2(self) -> None:
        code, _, err = run_main(["ago", "--year", "0", "--as-of", "2026"])
        self.assertEqual(code, 2)
        self.assertIn("错误：", err)


class TestCliScale(unittest.TestCase):
    def test_writes_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "scale.html")
            code, out, err = run_main(["scale", "--year", "1997", "-o", path])
            self.assertEqual(code, 0)
            self.assertIn("年代尺已生成", out)
            self.assertIn("20 世纪 90 年代", out)
            self.assertEqual(err, "")
            self.assertTrue(os.path.exists(path))

    def test_output_parseable(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "scale.html")
            run_main(["scale", "--year", "-221", "-o", path])
            with open(path, encoding="utf-8") as handle:
                content = handle.read()
            parser = parse_tags(content)
            self.assertIn("svg", parser.tags)
            self.assertIn("公元前 3 世纪", content)

    def test_zero_year_returns_2(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "scale.html")
            code, _, err = run_main(["scale", "--year", "0", "-o", path])
            self.assertEqual(code, 2)
            self.assertIn("错误：", err)
            self.assertFalse(os.path.exists(path))

    def test_write_failure_returns_2(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "missing", "scale.html")
            code, _, err = run_main(["scale", "--year", "1997", "-o", path])
            self.assertEqual(code, 2)
            self.assertIn("错误：", err)

    def test_output_required(self) -> None:
        with self.assertRaises(SystemExit) as ctx:
            run_main(["scale", "--year", "1997"])
        self.assertEqual(ctx.exception.code, 2)


class TestCliSheet(unittest.TestCase):
    def test_writes_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "sheet.html")
            code, out, err = run_main(
                ["sheet", "--count", "6", "--seed", "1", "-o", path]
            )
            self.assertEqual(code, 0)
            self.assertIn("练习纸已生成", out)
            self.assertIn("6 题", out)
            self.assertNotIn("含答案", out)
            self.assertEqual(err, "")
            with open(path, encoding="utf-8") as handle:
                content = handle.read()
            self.assertTrue(content.startswith("<!DOCTYPE html>"))
            self.assertNotIn("参考答案", content)

    def test_answers_flag(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "sheet_answers.html")
            code, out, _ = run_main(
                ["sheet", "--count", "4", "--seed", "2", "-o", path, "--answers"]
            )
            self.assertEqual(code, 0)
            self.assertIn("含答案", out)
            with open(path, encoding="utf-8") as handle:
                content = handle.read()
            self.assertIn("参考答案", content)

    def test_seed_reproducible(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            first = os.path.join(tmp, "a.html")
            second = os.path.join(tmp, "b.html")
            third = os.path.join(tmp, "c.html")
            run_main(["sheet", "--count", "5", "--seed", "7", "-o", first])
            run_main(["sheet", "--count", "5", "--seed", "7", "-o", second])
            run_main(["sheet", "--count", "5", "--seed", "8", "-o", third])
            with open(first, encoding="utf-8") as handle:
                first_text = handle.read()
            with open(second, encoding="utf-8") as handle:
                second_text = handle.read()
            with open(third, encoding="utf-8") as handle:
                third_text = handle.read()
            self.assertEqual(first_text, second_text)
            self.assertNotEqual(first_text, third_text)

    def test_parseable_output(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "sheet.html")
            run_main(["sheet", "--count", "4", "--seed", "0", "-o", path])
            with open(path, encoding="utf-8") as handle:
                content = handle.read()
            parser = parse_tags(content)
            self.assertIn("ol", parser.tags)
            self.assertIn("li", parser.tags)
            self.assertIn("svg", parser.tags)

    def test_bad_count(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "sheet.html")
            code, _, err = run_main(["sheet", "--count", "0", "-o", path])
            self.assertEqual(code, 2)
            self.assertIn("错误：", err)
            self.assertFalse(os.path.exists(path))

    def test_bad_seed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "sheet.html")
            code, _, err = run_main(
                ["sheet", "--count", "5", "--seed", "-2", "-o", path]
            )
            self.assertEqual(code, 2)
            self.assertIn("错误：", err)

    def test_write_failure_returns_2(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "missing_dir", "sheet.html")
            code, _, err = run_main(["sheet", "--count", "3", "-o", path])
            self.assertEqual(code, 2)
            self.assertIn("错误：", err)

    def test_output_required(self) -> None:
        with self.assertRaises(SystemExit) as ctx:
            run_main(["sheet", "--count", "3"])
        self.assertEqual(ctx.exception.code, 2)


class TestCliDemo(unittest.TestCase):
    def test_writes_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "demo.html")
            code, out, err = run_main(["demo", "-o", path])
            self.assertEqual(code, 0)
            self.assertIn("演示页已生成", out)
            self.assertEqual(err, "")
            with open(path, encoding="utf-8") as handle:
                content = handle.read()
            self.assertIn("<svg", content)

    def test_output_parseable(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "demo.html")
            run_main(["demo", "-o", path])
            with open(path, encoding="utf-8") as handle:
                content = handle.read()
            parser = parse_tags(content)
            self.assertIn("html", parser.tags)
            self.assertIn("table", parser.tags)
            self.assertNotIn("<script", content)

    def test_write_failure_returns_2(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "no_such_dir", "demo.html")
            code, _, err = run_main(["demo", "-o", path])
            self.assertEqual(code, 2)
            self.assertIn("错误：", err)


class TestCliGeneral(unittest.TestCase):
    def test_no_subcommand_returns_2(self) -> None:
        code, out, err = run_main([])
        self.assertEqual(code, 2)
        self.assertEqual(out, "")
        self.assertIn("错误：", err)

    def test_unknown_subcommand_exit_2(self) -> None:
        with self.assertRaises(SystemExit) as ctx:
            run_main(["unknown"])
        self.assertEqual(ctx.exception.code, 2)

    def test_century_help_exit_zero(self) -> None:
        with self.assertRaises(SystemExit) as ctx:
            run_main(["century", "--help"])
        self.assertEqual(ctx.exception.code, 0)


class TestPackageSurface(unittest.TestCase):
    def test_version(self) -> None:
        self.assertEqual(eraconvert.__version__, "0.1.0")

    def test_api_exports(self) -> None:
        for name in (
            "century_of",
            "decade_of",
            "describe",
            "year_range",
            "years_ago",
            "make_questions",
            "render_sheet",
            "render_scale",
            "render_demo",
            "DECADES",
        ):
            self.assertTrue(hasattr(eraconvert, name))

    def test_decades_tuple(self) -> None:
        self.assertEqual(DECADES, (0, 10, 20, 30, 40, 50, 60, 70, 80, 90))

    def test_question_dataclass_defaults(self) -> None:
        item = Question("century", "题干", "答案", "解析")
        self.assertEqual(item.figure, "")


if __name__ == "__main__":
    unittest.main()
