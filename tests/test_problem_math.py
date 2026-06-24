#!/usr/bin/env python3
"""Problem 객체의 수학적 불변조건을 검증한다."""

from __future__ import annotations

import random
import re
import sys
import unittest
from decimal import Decimal
from fractions import Fraction
from pathlib import Path


SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))

from create_worksheet import DIFFICULTIES, UNITS, Problem, day_clock_text, make_problem_for_difficulty  # noqa: E402
from difficulty_contracts import UNIT_GROUPS, group_for_unit  # noqa: E402
from ebsmath_profiles import EBS_PATHS, GROUP_FOCUSES, profile_for  # noqa: E402
from iscream_profiles import ALLOWED_COUNTS, GROUP_POLICIES, profile_for as iscream_profile_for  # noqa: E402


def generated_problems(per_case: int = 12):
    """지원하는 모든 학년·단원·난이도에서 재현 가능한 문제를 만든다."""
    for grade, units in UNITS.items():
        for unit in units:
            for difficulty in DIFFICULTIES:
                for seed in (0, 17, 104729):
                    rng = random.Random(seed)
                    for index in range(per_case):
                        yield grade, unit, difficulty, make_problem_for_difficulty(
                            grade, unit, rng, index, difficulty
                        )


def decimal_number(text: str) -> Decimal:
    match = re.search(r"-?[\d,]+(?:\.\d+)?", text)
    if not match:
        raise AssertionError(f"숫자를 찾을 수 없습니다: {text!r}")
    return Decimal(match.group().replace(",", ""))


class ProblemMathTests(unittest.TestCase):
    def test_every_supported_unit_has_exactly_one_difficulty_contract(self):
        supported = {unit for units in UNITS.values() for unit in units}
        contracted = set().union(*UNIT_GROUPS.values())
        self.assertEqual(contracted, supported)
        for unit in supported:
            self.assertIn(group_for_unit(unit), UNIT_GROUPS)

    def test_every_supported_case_returns_a_well_formed_problem(self):
        for grade, unit, difficulty, problem in generated_problems(4):
            with self.subTest(grade=grade, unit=unit, difficulty=difficulty):
                self.assertIsInstance(problem, Problem)
                self.assertTrue(problem.question.strip())
                self.assertTrue(problem.answer.strip())
                self.assertIn(problem.level, ("기본", "개념", "실력"))
                self.assertNotIn("정답:", problem.question)
                self.assertIsNone(
                    re.search(r"\(\s+\)", problem.question),
                    "공백뿐인 괄호형 답란은 문제 본문에 표시하지 않아야 합니다.",
                )
                self.assertIsNotNone(problem.meta)
                self.assertIn("ebsmath", problem.meta)
                self.assertIn("iscream", problem.meta)
                self.assertTrue(problem.meta["ebsmath"]["targets"])
                if problem.visual is not None:
                    self.assertIsInstance(problem.visual, dict)
                    self.assertIn("type", problem.visual)

    def test_binary_calculation_answers_are_correct(self):
        pattern = re.compile(
            r"(-?[\d,]+(?:\.\d+)?(?:/\d+)?)\s*([+\-×])\s*"
            r"(-?[\d,]+(?:\.\d+)?(?:/\d+)?)\s*=",
        )
        checked = 0
        for grade, unit, difficulty, problem in generated_problems():
            match = pattern.search(problem.question)
            if not match or "혼합계산" == unit:
                continue
            left, operator, right = match.groups()
            left_value = Fraction(left.replace(",", ""))
            right_value = Fraction(right.replace(",", ""))
            expected = left_value + right_value if operator == "+" else (
                left_value - right_value if operator == "-" else left_value * right_value
            )
            with self.subTest(grade=grade, unit=unit, difficulty=difficulty, question=problem.question):
                self.assertEqual(Fraction(problem.answer.replace(",", "")), expected)
            checked += 1
        self.assertGreater(checked, 900, "계산식 표본이 충분히 실행되어야 합니다.")

    def test_division_quotient_and_remainder_are_correct(self):
        pattern = re.compile(r"([\d,]+)\s*÷\s*([\d,]+)\s*=")
        answer_pattern = re.compile(r"몫\s*(\d+),\s*나머지\s*(\d+)")
        checked = 0
        for grade, unit, difficulty, problem in generated_problems():
            if unit != "자연수의 나눗셈":
                continue
            match = pattern.search(problem.question)
            if not match:
                continue
            dividend, divisor = (int(value.replace(",", "")) for value in match.groups())
            remainder_answer = answer_pattern.fullmatch(problem.answer)
            if remainder_answer:
                quotient, remainder = map(int, remainder_answer.groups())
            else:
                quotient, remainder = int(problem.answer.replace(",", "")), 0
            with self.subTest(grade=grade, unit=unit, difficulty=difficulty, question=problem.question):
                self.assertGreater(divisor, 0)
                self.assertGreaterEqual(remainder, 0)
                self.assertLess(remainder, divisor)
                self.assertEqual(dividend, divisor * quotient + remainder)
            checked += 1
        self.assertGreater(checked, 100, "자연수 나눗셈 표본이 충분히 실행되어야 합니다.")

    def test_all_fraction_denominators_are_positive(self):
        checked = 0
        for grade, unit, difficulty, problem in generated_problems():
            if "분수" not in unit and unit != "약분과 통분":
                continue
            texts = (problem.question, problem.answer)
            for text in texts:
                denominators = [int(d) for d in re.findall(r"\d+\s*/\s*(\d+)", text)]
                with self.subTest(grade=grade, unit=unit, difficulty=difficulty, text=text):
                    self.assertTrue(all(d > 0 for d in denominators))
                checked += len(denominators)
            if problem.visual and problem.visual["type"] == "fraction_bar":
                self.assertGreater(problem.visual["denominator"], 0)
                self.assertEqual(
                    Fraction(problem.visual["numerator"], problem.visual["denominator"]),
                    Fraction(problem.answer),
                )
        self.assertGreater(checked, 1000, "분수 표본이 충분히 실행되어야 합니다.")

    def test_visual_data_and_answers_are_consistent(self):
        checked_types = set()
        for grade, unit, difficulty, problem in generated_problems():
            visual = problem.visual
            if not visual:
                continue
            visual_type = visual["type"]
            checked_types.add(visual_type)
            with self.subTest(grade=grade, unit=unit, difficulty=difficulty, visual=visual):
                if visual_type == "clock":
                    if problem.meta and problem.meta["type"] == "clock_offset":
                        self.assertEqual(problem.meta["result"], problem.meta["start"] + problem.meta["delta"])
                    else:
                        minute = visual["minute"]
                        expected = f"{visual['hour']}시" if minute == 0 else f"{visual['hour']}시 {minute:02d}분"
                        self.assertEqual(problem.answer, expected)
                elif visual_type == "fraction_bar":
                    self.assertEqual(
                        Fraction(problem.answer),
                        Fraction(visual["numerator"], visual["denominator"]),
                    )
                elif visual_type == "ruler":
                    self.assertEqual(decimal_number(problem.answer), Decimal(visual["length"]))
                elif visual_type == "measuring_cup":
                    self.assertEqual(decimal_number(problem.answer), Decimal(visual["value"]))
                elif visual_type == "angle":
                    angle = visual["angle"]
                    expected = "예각" if angle < 90 else "직각" if angle == 90 else "둔각"
                    self.assertEqual(problem.answer, expected)
                elif visual_type == "rectangle":
                    width, height = visual["width"], visual["height"]
                    expected = width * height if "넓이" in problem.question else 2 * (width + height)
                    self.assertEqual(decimal_number(problem.answer), Decimal(expected))
                elif visual_type == "circle":
                    radius = Decimal(visual["radius"])
                    expected = radius * radius * Decimal("3.14") if "넓이" in problem.question else 2 * radius * Decimal("3.14")
                    self.assertEqual(decimal_number(problem.answer), expected)
                elif visual_type == "bar_chart":
                    maximum = max(visual["values"])
                    winners = [label for label, value in zip(visual["labels"], visual["values"]) if value == maximum]
                    self.assertEqual(len(winners), 1, "최댓값이 여럿이면 답이 하나로 결정되지 않습니다.")
                    self.assertEqual(problem.answer, f"{winners[0]}요일")
                elif visual_type == "blocks":
                    if problem.meta and problem.meta.get("type") == "blocks_layers":
                        self.assertEqual(problem.answer, f"{problem.meta['result']}개")
                    else:
                        self.assertEqual(problem.answer, f"{visual['cols'] * visual['rows']}개")
                elif visual_type == "polygon" and "shape" in visual and not visual.get("symmetry"):
                    if problem.meta and problem.meta.get("type") == "polygon_vertices":
                        self.assertEqual(problem.answer, f"{problem.meta['result']}개")
                    else:
                        self.assertEqual(problem.answer, visual["shape"])
                elif visual_type == "solid" and visual["shape"] in {"각기둥", "각뿔", "원기둥", "원뿔", "구"}:
                    self.assertEqual(problem.answer, visual["shape"])

        self.assertTrue(
            {"clock", "fraction_bar", "ruler", "measuring_cup", "angle", "rectangle", "circle", "bar_chart", "blocks"}
            <= checked_types
        )

    def test_hard_time_uses_varied_skill_problem_types(self):
        rng = random.Random(20260624)
        problems = [make_problem_for_difficulty(3, "시간", rng, i, "어려움") for i in range(18)]
        problem_types = {problem.meta["type"] for problem in problems if problem.meta}
        self.assertTrue(
            {"clock_offset", "duration_add", "duration_subtract", "finish_time", "start_time", "duration_compare"}
            <= problem_types
        )
        self.assertTrue(all(problem.level == "실력" for problem in problems))
        self.assertGreaterEqual(sum("활동" in problem.question or "행사" in problem.question for problem in problems), 6)

    def test_every_grade_unit_has_an_ebsmath_profile(self):
        supported = {(grade, unit) for grade, units in UNITS.items() for unit in units}
        self.assertEqual(set(EBS_PATHS), supported)
        self.assertEqual(set(GROUP_FOCUSES), set(UNIT_GROUPS))
        for grade, unit in supported:
            for difficulty in DIFFICULTIES:
                with self.subTest(grade=grade, unit=unit, difficulty=difficulty):
                    profile = profile_for(grade, unit, difficulty)
                    self.assertTrue(profile["semester"])
                    self.assertTrue(profile["area"])
                    self.assertTrue(profile["ebs_unit"])
                    self.assertIn(profile["profile_level"], ("기본", "기본+실력", "실력"))
                    self.assertGreaterEqual(len(profile["targets"]), 3)

    def test_every_grade_unit_has_an_iscream_profile(self):
        supported = {(grade, unit) for grade, units in UNITS.items() for unit in units}
        self.assertEqual(set(GROUP_POLICIES), set(UNIT_GROUPS))
        self.assertEqual(ALLOWED_COUNTS, (8, 12, 16, 20))
        for grade, unit in supported:
            for difficulty in DIFFICULTIES:
                with self.subTest(grade=grade, unit=unit, difficulty=difficulty):
                    profile = iscream_profile_for(grade, unit, difficulty)
                    expected_mode = "basic" if difficulty == "쉬움" else "mixed"
                    self.assertEqual(profile["mode"], expected_mode)
                    self.assertTrue(profile["type_policy"])
                    self.assertTrue(profile["answer_policy"])

    def test_iscream_composition_override_is_recorded(self):
        for composition in ("basic", "mixed"):
            rng = random.Random(20260624)
            problems = [
                make_problem_for_difficulty(4, "자연수의 곱셈", rng, index, "보통", composition)
                for index in range(8)
            ]
            self.assertTrue(all(problem.meta["iscream"]["mode"] == composition for problem in problems))

    def test_iscream_mixed_decimal_division_uses_multiple_problem_types(self):
        rng = random.Random(20260624)
        problems = [
            make_problem_for_difficulty(6, "소수의 나눗셈", rng, index, "어려움", "mixed")
            for index in range(12)
        ]
        self.assertGreaterEqual(len({problem.meta.get("type") for problem in problems}), 3)

    def test_time_problem_metadata_is_mathematically_consistent(self):
        for difficulty in DIFFICULTIES:
            rng = random.Random(314159)
            for index in range(30):
                problem = make_problem_for_difficulty(3, "시간", rng, index, difficulty)
                meta = problem.meta or {}
                kind = meta.get("type")
                with self.subTest(difficulty=difficulty, index=index, kind=kind):
                    if kind == "clock_offset":
                        self.assertEqual(meta["result"], meta["start"] + meta["delta"])
                    elif kind == "duration_add":
                        self.assertEqual(meta["result"], meta["left"] + meta["right"])
                    elif kind == "duration_subtract":
                        self.assertEqual(meta["result"], meta["left"] - meta["right"])
                        self.assertGreaterEqual(meta["result"], 0)
                    elif kind == "finish_time":
                        self.assertEqual(meta["result"], meta["start"] + meta["duration"])
                    elif kind == "start_time":
                        self.assertEqual(meta["result"], meta["finish"] - meta["duration"])
                    elif kind == "duration_compare":
                        self.assertEqual(meta["difference"], meta["second"] - meta["first"])

    def test_noon_uses_elementary_school_friendly_wording(self):
        self.assertEqual(day_clock_text(12 * 60), "낮 12시")
        self.assertEqual(day_clock_text(12 * 60 + 15), "낮 12시 15분")

    def test_ebsmath_skill_metadata_is_mathematically_consistent(self):
        for grade, units in UNITS.items():
            for unit in units:
                rng = random.Random(grade * 1000 + len(unit))
                for index in range(12):
                    problem = make_problem_for_difficulty(grade, unit, rng, index, "어려움")
                    meta = problem.meta or {}
                    kind = meta.get("type")
                    with self.subTest(grade=grade, unit=unit, index=index, kind=kind):
                        self.assertEqual(problem.level, "실력")
                        if kind == "number_between":
                            self.assertLess(meta["lower"], meta["result"])
                            self.assertLess(meta["result"], meta["upper"])
                        elif kind == "add_inverse":
                            self.assertEqual(meta["result"] + meta["known"], meta["total"])
                        elif kind == "two_step_add_subtract":
                            self.assertEqual(meta["result"], meta["start"] - meta["subtract"] + meta["add"])
                        elif kind == "multiplication_inverse":
                            self.assertEqual(meta["result"] * meta["factor"], meta["product"])
                        elif kind == "division_remainder_context":
                            self.assertEqual(meta["total"], meta["divisor"] * meta["quotient"] + meta["remainder"])
                            self.assertLess(meta["remainder"], meta["divisor"])
                        elif kind in {"decimal_multiplication_inverse", "decimal_multiplication_context"}:
                            self.assertEqual(meta["product_scaled"], meta["factor_scaled"] * meta["multiplier"])
                        elif kind in {"decimal_division_inverse", "decimal_division_context"}:
                            self.assertEqual(meta["dividend_scaled"], meta["divisor_scaled"] * meta["quotient"])
                        elif kind == "equivalent_fraction_missing":
                            self.assertEqual(meta["result"], meta["numerator"] * meta["multiple"])
                        elif kind == "fraction_addition_inverse":
                            self.assertEqual(Fraction(*meta["first"]) + Fraction(*meta["second"]), Fraction(*meta["total"]))
                        elif kind == "fraction_subtraction_context":
                            self.assertEqual(Fraction(*meta["first"]) - Fraction(*meta["second"]), Fraction(*meta["result"]))
                        elif kind == "fraction_multiplication_context":
                            self.assertEqual(Fraction(*meta["fraction"]) * meta["multiplier"], Fraction(*meta["result"]))
                        elif kind == "fraction_division_context":
                            self.assertEqual(Fraction(*meta["total"]) / meta["divisor"], Fraction(*meta["result"]))
                        elif kind in {"length_compare", "duration_compare"}:
                            self.assertEqual(meta["difference"], meta["second"] - meta["first"])
                        elif kind == "capacity_subtract":
                            self.assertEqual(meta["result"], meta["start"] - meta["used"])
                        elif kind == "angle_complement":
                            self.assertEqual(meta["angle"] + meta["result"], 90)
                        elif kind == "rectangle_missing_side":
                            self.assertEqual(meta["perimeter"], 2 * (meta["width"] + meta["result"]))
                        elif kind == "blocks_layers":
                            self.assertEqual(meta["result"], meta["cols"] * meta["rows"] * meta["layers"])
                        elif kind == "cuboid_missing_height":
                            self.assertEqual(meta["volume"], meta["width"] * meta["depth"] * meta["result"])
                        elif kind == "pattern_missing_middle":
                            self.assertEqual(meta["result"], meta["start"] + 2 * meta["step"])
                        elif kind == "average_missing_value":
                            self.assertEqual(sum(meta["known"]) + meta["result"], meta["average"] * 4)


if __name__ == "__main__":
    unittest.main()
