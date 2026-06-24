#!/usr/bin/env python3
import argparse
import math
import random
import re
import textwrap
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path
from tempfile import TemporaryDirectory

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

from ebsmath_profiles import profile_for as ebsmath_profile_for
from iscream_profiles import COMPOSITIONS, profile_for as iscream_profile_for, resolve_composition
from visuals import render_visual


UNITS = {
    1: ["1부터 9까지의 수", "두 자리의 수", "100까지의 수", "덧셈과 뺄셈", "시계보기", "규칙찾기"],
    2: ["세 자리수", "덧셈과 뺄셈", "네 자리수", "구구단 연습", "시각과 시간", "달력보기", "길이재기", "규칙찾기", "도형"],
    3: ["자연수의 덧셈", "자연수의 뺄셈", "자연수의 나눗셈", "자연수의 곱셈", "분수", "소수", "들이와 무게", "길이", "시간", "평면도형"],
    4: ["큰 수", "각도", "자연수의 곱셈", "자연수의 나눗셈", "평면도형의 이동", "분수의 덧셈과 뺄셈", "삼각형", "소수", "사각형"],
    5: ["혼합계산", "약수와 배수", "약분과 통분", "분수의 덧셈과 뺄셈", "다각형의 둘레와 넓이", "수의 범위와 어림하기", "분수의 곱셈", "합동과 대칭", "소수의 곱셈", "평균과 가능성"],
    6: ["분수의 나눗셈", "각기둥과 각뿔", "비와 비율", "소수의 곱셈", "소수의 나눗셈", "쌓기나무", "여러가지의 그래프", "직육면체의 부피와 겉넓이", "원의 둘레와 넓이", "원기둥, 원뿔, 구"],
}

DIFFICULTIES = ("쉬움", "보통", "어려움")


@dataclass
class Problem:
    question: str
    answer: str
    level: str
    work: str = ""
    visual: dict | None = None
    meta: dict | None = None

    def __post_init__(self):
        # 문제지에는 공백만 들어 있는 괄호형 답란을 표시하지 않는다.
        # 계산식의 의미 있는 괄호는 유지하고, 제거된 답란 자리의 빈 줄은
        # 학생이 답을 쓰는 여백으로 그대로 활용한다.
        self.question = re.sub(r"\(\s+\)", "", self.question)
        self.question = re.sub(r"[ \t]+\n", "\n", self.question).rstrip()


def factors(n):
    return [x for x in range(1, n + 1) if n % x == 0]


def fmt_frac(x):
    return str(x.numerator) if x.denominator == 1 else f"{x.numerator}/{x.denominator}"


def wrap_question_text(text, width=30):
    """두 단 시험지에서 긴 한국어 문장이 칼럼 밖으로 나가지 않게 줄바꿈한다."""
    wrapped = []
    for line in text.split("\n"):
        if len(line) <= width or re.search(r"\s{3,}", line):
            wrapped.append(line)
        else:
            wrapped.append(textwrap.fill(line, width=width, break_long_words=False, break_on_hyphens=False))
    return "\n".join(wrapped)


def number_problem(grade, unit, r, i):
    limit = 9 if unit == "1부터 9까지의 수" else 99 if unit == "두 자리의 수" else 100 if unit == "100까지의 수" else 999 if unit == "세 자리수" else 9999 if unit == "네 자리수" else 99_999_999
    n = r.randint(max(1, limit // 10), limit)
    mode = i % 4
    if mode == 0:
        return Problem(f"{n-1}, {n}, □에서 □ 안에 알맞은 수를 쓰세요.\n\n     {n-1}  →  {n}  →  □", str(n + 1), "기본")
    if mode == 1:
        place = 10 if limit < 1000 else 100 if limit < 10000 else 10000
        digit = (n // place) % 10
        return Problem(f"수 {n:,}에서 {place:,}의 자리 숫자가 나타내는 값을 쓰세요.\n\n                    (                 )", f"{digit * place:,}", "개념")
    if mode == 2:
        m = min(limit, n + r.randint(1, max(2, limit // 20)))
        return Problem(f"두 수의 크기를 비교하여 ○ 안에 >, <, = 중 알맞은 것을 쓰세요.\n\n          {n:,}   ○   {m:,}", ">" if n > m else "<" if n < m else "=", "기본")
    return Problem(f"{n:,}보다 {10 if limit > 100 else 1} 큰 수를 쓰세요.\n\n                    (                 )", f"{n + (10 if limit > 100 else 1):,}", "개념")


def arithmetic_problem(grade, unit, r, i, difficulty="보통"):
    is_sub = "뺄셈" in unit and "덧셈" not in unit
    is_add = "덧셈" in unit and "뺄셈" not in unit
    if "혼합" in unit:
        a, b, c = r.randint(20, 70), r.randint(3, 12), r.randint(2, 8)
        ans = a - b * c
        return Problem(f"계산하세요.\n\n          {a} - {b} × {c} = (                 )", str(ans), "개념", f"곱셈을 먼저 계산하면 {a}-{b*c}={ans}")
    maxn = 9 if grade == 1 else 99 if grade == 2 else 9999
    if difficulty == "쉬움":
        upper = max(9, maxn // 3)
        a, b = r.randint(max(2, upper // 4), upper), r.randint(1, max(2, upper // 4))
    elif difficulty == "어려움":
        a, b = r.randint(maxn // 2, maxn), r.randint(max(2, maxn // 4), max(3, maxn // 2))
    else:
        a, b = r.randint(maxn // 4, maxn), r.randint(1, maxn // 3)
    op = "+" if is_add else "-" if is_sub else ("+" if i % 2 == 0 else "-")
    if op == "-" and b > a:
        a, b = b, a
    ans = a + b if op == "+" else a - b
    prompt = "계산하세요." if i % 3 else "식을 세로셈으로 계산하세요."
    return Problem(f"{prompt}\n\n          {a:,} {op} {b:,} = (                 )", f"{ans:,}", "기본" if i % 2 == 0 else "개념")


def multiply_divide_problem(grade, unit, r, i, difficulty="보통"):
    if "구구단" in unit:
        low, high = (2, 5) if difficulty == "쉬움" else (6, 9) if difficulty == "어려움" else (2, 9)
        a, b = r.randint(low, high), r.randint(low, high)
        return Problem(f"빈칸에 알맞은 수를 쓰세요.\n\n          {a} × {b} = (                 )", str(a*b), "기본")
    if "나눗셈" in unit:
        if difficulty == "쉬움":
            d, q = r.randint(2, 5), r.randint(2, 9)
            rem = 0
        elif difficulty == "어려움":
            d = r.randint(6, 9 if grade <= 3 else 30)
            q = r.randint(10, 20 if grade <= 3 else 200)
            rem = r.randint(1, d - 1) if i % 2 else 0
        else:
            d = r.randint(2, 9 if grade <= 3 else 30)
            q = r.randint(2, 20 if grade <= 3 else 200)
            rem = 0 if i % 3 else r.randint(1, d - 1)
        n = d * q + rem
        answer = str(q) if rem == 0 else f"몫 {q}, 나머지 {rem}"
        return Problem(f"계산하세요.\n\n          {n} ÷ {d} = (                 )", answer, "기본" if rem == 0 else "개념")
    if difficulty == "쉬움":
        a = r.randint(2, 20 if grade >= 3 else 5)
        b = r.randint(2, 5)
    elif difficulty == "어려움":
        a = r.randint(50, 999 if grade >= 3 else 9)
        b = r.randint(6, 9 if grade <= 3 else 99)
    else:
        a = r.randint(2, 99 if grade >= 3 else 9)
        b = r.randint(2, 99 if grade >= 4 else 9)
    return Problem(f"계산하세요.\n\n          {a} × {b} = (                 )", f"{a*b:,}", "기본" if i % 2 == 0 else "개념")


def fraction_problem(grade, unit, r, i):
    d1 = r.randint(2, 9)
    if "약분과 통분" in unit:
        if i % 2 == 0:
            k, n = r.randint(2, 6), r.randint(1, d1 - 1)
            f = Fraction(n*k, d1*k)
            return Problem(f"다음 분수를 기약분수로 나타내세요.\n\n          {n*k}/{d1*k} = (                 )", fmt_frac(f), "기본")
        d2 = r.randint(2, 9)
        l = math.lcm(d1, d2)
        return Problem(f"{d1}과 {d2}의 최소공배수를 공통분모로 하여 두 분수 1/{d1}, 1/{d2}를 통분하세요.", f"{l//d1}/{l}, {l//d2}/{l}", "개념")
    if "곱셈" in unit:
        a, b, c, d = r.randint(1, d1), d1, r.randint(1, 6), r.randint(2, 8)
        ans = Fraction(a, b) * Fraction(c, d)
        return Problem(f"계산하고 기약분수로 나타내세요.\n\n          {a}/{b} × {c}/{d} = (                 )", fmt_frac(ans), "기본")
    if "나눗셈" in unit:
        a, b, c, d = r.randint(1, d1), d1, r.randint(1, 6), r.randint(2, 8)
        ans = Fraction(a, b) / Fraction(c, d)
        return Problem(f"계산하고 기약분수로 나타내세요.\n\n          {a}/{b} ÷ {c}/{d} = (                 )", fmt_frac(ans), "개념", "나누는 수의 역수를 곱합니다.")
    if "덧셈과 뺄셈" in unit:
        d2 = d1 if grade == 4 else r.randint(2, 9)
        a, b = r.randint(1, d1 - 1), r.randint(1, d2 - 1)
        op = "+" if i % 2 == 0 else "-"
        x, y = Fraction(a, d1), Fraction(b, d2)
        if op == "-" and x < y:
            x, y = y, x
        ans = x + y if op == "+" else x - y
        return Problem(f"계산하고 기약분수로 나타내세요.\n\n          {fmt_frac(x)} {op} {fmt_frac(y)} = (                 )", fmt_frac(ans), "기본" if d1 == d2 else "개념")
    n = r.randint(1, d1 - 1)
    return Problem(
        "색칠한 부분을 분수로 나타내세요.\n\n                    (                 )",
        f"{n}/{d1}",
        "기본" if i % 2 == 0 else "개념",
        visual={"type": "fraction_bar", "numerator": n, "denominator": d1},
    )


def decimal_problem(grade, unit, r, i):
    a = r.randint(11, 999) / 10
    b = r.randint(2, 99) / 10
    if "곱셈" in unit:
        ans = a * b
        return Problem(f"계산하세요.\n\n          {a:g} × {b:g} = (                 )", f"{ans:g}", "기본")
    if "나눗셈" in unit:
        q = r.randint(2, 30) / 10
        n = b * q
        return Problem(f"계산하세요.\n\n          {n:g} ÷ {b:g} = (                 )", f"{q:g}", "개념")
    if unit == "소수":
        return Problem(f"{a:g}에서 소수 첫째 자리 숫자가 나타내는 값을 쓰세요.\n\n                    (                 )", f"{(int(round(a*10))%10)/10:g}", "개념")
    return Problem(f"계산하세요.\n\n          {a:g} + {b:g} = (                 )", f"{a+b:g}", "기본")


def clock_text(total_minutes):
    total_minutes %= 12 * 60
    hour = (total_minutes // 60 - 1) % 12 + 1
    minute = total_minutes % 60
    return f"{hour}시" if minute == 0 else f"{hour}시 {minute:02d}분"


def duration_text(total_minutes):
    return f"{total_minutes // 60}시간 {total_minutes % 60}분"


def day_clock_text(total_minutes):
    hour24 = (total_minutes // 60) % 24
    if hour24 == 12:
        return "낮 " + clock_text(total_minutes)
    return ("오전 " if hour24 < 12 else "오후 ") + clock_text(total_minutes)


def time_problem(grade, unit, r, i, difficulty):
    mode = i % (1 if unit == "시계보기" else 3 if difficulty == "쉬움" else 4 if difficulty == "보통" else 6)

    if unit == "시계보기" or mode == 0 and difficulty != "어려움":
        minute_choices = [0, 30] if difficulty == "쉬움" else [0, 10, 20, 30, 40, 50]
        hour, minute = r.randint(1, 12), r.choice(minute_choices)
        return Problem(
            "시계가 나타내는 시각을 쓰세요.\n\n                    (                 )",
            clock_text(hour * 60 + minute),
            "기본",
            visual={"type": "clock", "hour": hour, "minute": minute},
            meta={"type": "clock_read", "time": hour * 60 + minute},
        )

    if difficulty == "쉬움":
        hour = r.randint(1, 11)
        minute = r.choice([0, 10, 20, 30])
        delta = r.choice([10, 20])
        direction = 1 if mode == 1 else -1
        result = hour * 60 + minute + direction * delta
        word = "뒤" if direction == 1 else "전"
        return Problem(
            f"{hour}시 {minute:02d}분에서 {delta}분 {word}의 시각을 쓰세요.\n\n                    (                 )",
            clock_text(result),
            "기본",
            meta={"type": "clock_offset", "start": hour * 60 + minute, "delta": direction * delta, "result": result},
        )

    if difficulty == "보통":
        hour, minute = r.randint(1, 12), r.choice([10, 20, 30, 40, 50])
        if mode == 0:
            return Problem(
                "시계가 나타내는 시각을 쓰세요.\n\n                    (                 )",
                clock_text(hour * 60 + minute),
                "기본",
                visual={"type": "clock", "hour": hour, "minute": minute},
                meta={"type": "clock_read", "time": hour * 60 + minute},
            )
        delta = r.choice([20, 30, 40, 50])
        direction = -1 if mode == 2 else 1
        result = hour * 60 + minute + direction * delta
        word = "전" if direction == -1 else "뒤"
        return Problem(
            f"{hour}시 {minute:02d}분에서 {delta}분 {word}의 시각을 쓰세요.\n\n                    (                 )",
            clock_text(result),
            "개념",
            "1시간을 60분으로 바꾸어 계산할 수 있습니다.",
            meta={"type": "clock_offset", "start": hour * 60 + minute, "delta": direction * delta, "result": result},
        )

    # 어려움: EBSMath의 '실력'형 구성처럼 단위 경계를 넘는 계산과 역산,
    # 실생활 적용을 고르게 섞되 3학년 교육과정 안에서 해결되게 한다.
    if mode == 0:
        hour, minute, delta = r.randint(1, 11), r.choice([35, 40, 45, 50, 55]), r.choice([35, 45, 55, 65])
        result = hour * 60 + minute + delta
        return Problem(
            f"{hour}시 {minute:02d}분에서 {delta}분 뒤의 시각을 쓰세요.\n\n                    (                 )",
            clock_text(result),
            "실력",
            "분의 합이 60분 이상이면 1시간을 받아올림합니다.",
            visual={"type": "clock", "hour": hour, "minute": minute},
            meta={"type": "clock_offset", "start": hour * 60 + minute, "delta": delta, "result": result},
        )
    if mode == 1:
        first = r.randint(1, 3) * 60 + r.choice([35, 40, 45, 50])
        second = r.randint(1, 2) * 60 + r.choice([20, 25, 30, 35, 40])
        result = first + second
        return Problem(
            f"{duration_text(first)}과 {duration_text(second)}을 더하면 얼마인가요?\n\n                    (                 )",
            duration_text(result),
            "실력",
            "분끼리 더한 값이 60분 이상이면 시간으로 바꿉니다.",
            meta={"type": "duration_add", "left": first, "right": second, "result": result},
        )
    if mode == 2:
        smaller = r.randint(1, 2) * 60 + r.choice([35, 40, 45, 50])
        larger = smaller + r.randint(1, 3) * 60 + r.choice([15, 20, 25, 30])
        result = larger - smaller
        return Problem(
            f"{duration_text(larger)}에서 {duration_text(smaller)}을 빼면 얼마인가요?\n\n                    (                 )",
            duration_text(result),
            "실력",
            "분이 부족하면 1시간을 60분으로 바꾸어 계산합니다.",
            meta={"type": "duration_subtract", "left": larger, "right": smaller, "result": result},
        )
    if mode == 3:
        start = r.randint(8, 11) * 60 + r.choice([25, 35, 40, 45, 50])
        duration = r.randint(1, 2) * 60 + r.choice([25, 35, 45, 50])
        result = start + duration
        return Problem(
            f"오전 {clock_text(start)}에 시작한 활동을 {duration_text(duration)} 동안 했습니다.\n활동이 끝난 시각을 쓰세요.\n\n                    (                 )",
            day_clock_text(result),
            "실력",
            "시작 시각에 활동한 시간을 더합니다.",
            meta={"type": "finish_time", "start": start, "duration": duration, "result": result},
        )
    if mode == 4:
        finish = r.randint(14, 18) * 60 + r.choice([10, 20, 30, 40, 50])
        duration = r.randint(1, 3) * 60 + r.choice([20, 30, 40, 50])
        result = finish - duration
        return Problem(
            f"어떤 행사가 오후 {clock_text(finish)}에 끝났고,\n행사 시간은 {duration_text(duration)}이었습니다.\n행사가 시작한 시각을 쓰세요.\n\n                    (                 )",
            day_clock_text(result),
            "실력",
            "끝난 시각에서 행사 시간을 뺍니다.",
            meta={"type": "start_time", "finish": finish, "duration": duration, "result": result},
        )
    first = r.randint(1, 3) * 60 + r.choice([15, 25, 35, 45])
    difference = r.choice([20, 30, 40, 50])
    second = first + difference
    return Problem(
        f"가 활동은 {duration_text(first)}, 나 활동은 {duration_text(second)} 걸렸습니다.\n어느 활동이 몇 분 더 오래 걸렸나요?\n\n                    (                 )",
        f"나 활동이 {difference}분 더 오래 걸렸습니다.",
        "실력",
        "두 활동 시간을 같은 단위로 나타내어 차를 구합니다.",
        meta={"type": "duration_compare", "first": first, "second": second, "difference": difference},
    )


def measure_geometry_problem(grade, unit, r, i, difficulty="보통"):
    if unit in ("시계보기", "시각과 시간", "시간"):
        return time_problem(grade, unit, r, i, difficulty)
    if unit == "달력보기":
        days, start = r.choice([30, 31]), r.randint(1, 7)
        day = r.randint(8, days)
        weekday = ["월", "화", "수", "목", "금", "토", "일"][(start + day - 2) % 7]
        return Problem(f"1일이 {['월','화','수','목','금','토','일'][start-1]}요일인 달에서 {day}일은 무슨 요일인가요?", f"{weekday}요일", "개념")
    if unit in ("길이재기", "길이"):
        if i % 2 == 0:
            length = r.randint(2, 9)
            return Problem(
                "자 위에 표시된 선분의 길이를 쓰세요.\n\n                    (                 )",
                f"{length} cm",
                "기본",
                visual={"type": "ruler", "length": length, "maximum": 10},
            )
        cm = r.randint(101, 899)
        return Problem(f"{cm} cm를 m와 cm로 나타내세요.\n\n                    (                 )", f"{cm//100} m {cm%100} cm", "기본")
    if unit == "들이와 무게":
        if i % 2 == 0:
            ml = r.choice([250, 500, 750, 1000, 1250, 1500, 1750])
            return Problem(
                "눈금에 표시된 들이를 쓰세요.\n\n                    (                 )",
                f"{ml} mL",
                "기본",
                visual={"type": "measuring_cup", "value": ml, "maximum": 2000},
            )
        ml = r.randint(1100, 4900)
        return Problem(f"{ml} mL를 L와 mL로 나타내세요.\n\n                    (                 )", f"{ml//1000} L {ml%1000} mL", "기본")
    if unit == "각도":
        angle = r.choice([30, 45, 60, 90, 110, 120, 135, 150])
        kind = "예각" if angle < 90 else "직각" if angle == 90 else "둔각"
        return Problem(
            "그림의 각은 예각, 직각, 둔각 중 무엇인가요?\n\n                    (                 )",
            kind,
            "개념",
            visual={"type": "angle", "angle": angle, "show_value": True},
        )
    if unit == "다각형의 둘레와 넓이":
        w, h = r.randint(3, 15), r.randint(2, 12)
        ask_area = i % 2 == 0
        return Problem(
            f"그림과 같은 직사각형의 {'넓이' if ask_area else '둘레'}를 구하세요.",
            f"{w*h} cm²" if ask_area else f"{2*(w+h)} cm",
            "기본",
            visual={"type": "rectangle", "width": w, "height": h},
        )
    if unit == "직육면체의 부피와 겉넓이":
        a, b, c = r.randint(2, 9), r.randint(2, 9), r.randint(2, 9)
        volume = i % 2 == 0
        ans = a*b*c if volume else 2*(a*b+b*c+a*c)
        return Problem(
            f"그림과 같은 직육면체의 {'부피' if volume else '겉넓이'}를 구하세요.",
            f"{ans} {'cm³' if volume else 'cm²'}",
            "기본",
            visual={"type": "solid", "shape": "직육면체", "width": a, "depth": b, "height": c},
        )
    if unit == "원의 둘레와 넓이":
        radius = r.randint(2, 10)
        area = i % 2 == 0
        ans = radius*radius*3.14 if area else 2*radius*3.14
        return Problem(
            f"원주율을 3.14로 하여 그림 속 원의 {'넓이' if area else '둘레'}를 구하세요.",
            f"{ans:g} {'cm²' if area else 'cm'}",
            "개념",
            visual={"type": "circle", "radius": radius},
        )
    visual_shapes = {
        "도형": ["삼각형", "직사각형", "정사각형", "오각형"],
        "평면도형": ["삼각형", "직사각형", "오각형", "육각형"],
        "삼각형": ["삼각형", "정삼각형"],
        "사각형": ["직사각형", "정사각형", "평행사변형", "사다리꼴"],
    }
    if unit in visual_shapes:
        shape = visual_shapes[unit][i % len(visual_shapes[unit])]
        return Problem(
            "그림에 알맞은 도형의 이름을 쓰세요.\n\n                    (                 )",
            shape,
            "기본" if i % 2 == 0 else "개념",
            visual={"type": "polygon", "shape": shape},
        )
    if unit == "평면도형의 이동":
        return Problem(
            "그림처럼 도형을 모양과 방향을 바꾸지 않고 옮기는 이동을 무엇이라고 하나요?",
            "평행이동",
            "개념",
            visual={"type": "transform"},
        )
    if unit == "합동과 대칭":
        return Problem(
            "점선을 따라 접었을 때 완전히 겹치는 도형을 무엇이라고 하나요?",
            "선대칭도형",
            "개념",
            visual={"type": "polygon", "shape": "오각형", "symmetry": True},
        )
    if unit == "각기둥과 각뿔":
        shape = "각기둥" if i % 2 == 0 else "각뿔"
        return Problem(
            "그림에 알맞은 입체도형의 이름을 쓰세요.",
            shape,
            "기본" if i % 2 == 0 else "개념",
            visual={"type": "solid", "shape": shape},
        )
    if unit == "쌓기나무":
        cols, rows = r.choice([(3, 2), (4, 2), (3, 3)])
        return Problem(
            "그림처럼 한 층으로 쌓은 쌓기나무는 모두 몇 개인가요?",
            f"{cols * rows}개",
            "기본",
            visual={"type": "blocks", "cols": cols, "rows": rows},
        )
    if unit == "원기둥, 원뿔, 구":
        shape = ["원기둥", "원뿔", "구"][i % 3]
        return Problem(
            "그림에 알맞은 입체도형의 이름을 쓰세요.",
            shape,
            "기본" if i % 2 == 0 else "개념",
            visual={"type": "solid", "shape": shape},
        )
    names = {
    }
    q, a = names.get(unit, ("이 단원의 핵심 개념을 한 가지 쓰세요.", unit))
    return Problem(q + "\n\n                    (                 )", a, "개념")


def relation_data_problem(grade, unit, r, i):
    if unit == "규칙찾기":
        start, step = r.randint(1, 20), r.randint(2, 9)
        seq = [start + step*x for x in range(5)]
        return Problem(f"수의 규칙을 찾아 빈칸에 알맞은 수를 쓰세요.\n\n          {'  ,  '.join(map(str,seq))}  ,  □", str(seq[-1] + step), "기본")
    if unit == "약수와 배수":
        n = r.randint(12, 60)
        if i % 2 == 0:
            return Problem(f"{n}의 약수를 모두 쓰세요.\n\n          (                                      )", ", ".join(map(str, factors(n))), "기본")
        m = r.randint(4, 12)
        return Problem(f"{m}의 배수 중 50보다 작은 수를 모두 쓰세요.", ", ".join(str(x) for x in range(m, 50, m)), "개념")
    if unit == "수의 범위와 어림하기":
        n = r.randint(1000, 9999)
        rounded = round(n, -2)
        return Problem(f"{n:,}을 백의 자리에서 반올림하여 나타내세요.", f"{rounded:,}", "기본")
    if unit == "비와 비율":
        a, b = r.randint(2, 12), r.randint(2, 12)
        g = math.gcd(a, b)
        return Problem(f"{a}:{b}를 가장 간단한 자연수의 비로 나타내세요.", f"{a//g}:{b//g}", "기본")
    if unit == "평균과 가능성":
        vals = [r.randint(5, 20) for _ in range(4)]
        total = sum(vals)
        vals[-1] += (-total) % 4
        return Problem(f"자료 {', '.join(map(str, vals))}의 평균을 구하세요.", str(sum(vals)//4), "기본")
    if unit == "여러가지의 그래프":
        vals = [r.randint(10, 40) for _ in range(4)]
        while vals.count(max(vals)) > 1:
            vals = [r.randint(10, 40) for _ in range(4)]
        labels = ["월", "화", "수", "목"]
        idx = vals.index(max(vals))
        return Problem(
            "막대그래프에서 값이 가장 큰 요일을 쓰세요.",
            f"{labels[idx]}요일",
            "개념",
            visual={"type": "bar_chart", "labels": labels, "values": vals},
        )
    return Problem("규칙이나 자료에서 알 수 있는 내용을 쓰세요.", "여러 답 가능", "개념")


def ebs_skill_problem(grade, unit, r, i):
    """EBSMath 실력형 초점을 반영한 단원군별 역산·조건·응용 문항."""
    group = ebsmath_profile_for(grade, unit, "어려움")["group"]

    if group == "number":
        limit = 9 if unit == "1부터 9까지의 수" else 50 if unit == "두 자리의 수" else 100 if unit == "100까지의 수" else 999 if unit == "세 자리수" else 9999 if unit == "네 자리수" else 99_999_999
        low = max(1, limit // 4)
        left = r.randint(low, max(low, limit - 3))
        right = min(limit, left + r.randint(2, max(2, limit // 20)))
        answer = r.randint(left + 1, right - 1) if right - left > 1 else left
        return Problem(
            f"{left:,}보다 크고 {right:,}보다 작은 수를 하나 쓰세요.\n\n                    (                 )",
            f"{answer:,}",
            "실력",
            "두 조건을 모두 만족하는 수를 찾습니다.",
            meta={"type": "number_between", "lower": left, "upper": right, "result": answer},
        )

    if group == "add_subtract" and unit != "혼합계산":
        limit = 9 if grade == 1 else 99 if grade == 2 else 999
        a = r.randint(max(2, limit // 3), max(3, limit * 2 // 3))
        b = r.randint(1, max(2, min(a - 1, limit // 4)))
        if i % 2:
            total = a + b
            return Problem(
                f"어떤 수에 {b}을 더했더니 {total}이 되었습니다. 어떤 수인가요?\n\n                    (                 )",
                str(a),
                "실력",
                "덧셈을 거꾸로 생각하여 뺄셈으로 구합니다.",
                meta={"type": "add_inverse", "known": b, "total": total, "result": a},
            )
        return Problem(
            f"구슬이 {a}개 있습니다.\n{b}개를 꺼내고 {b + 1}개를 넣었습니다.\n지금 몇 개인가요?\n\n                    (                 )",
            str(a - b + b + 1),
            "실력",
            "꺼낸 수를 빼고 새로 넣은 수를 더합니다.",
            meta={"type": "two_step_add_subtract", "start": a, "subtract": b, "add": b + 1, "result": a + 1},
        )

    if group == "multiply_divide":
        if "구구단" in unit or "곱셈" in unit:
            a = r.randint(3, 9)
            b = r.randint(3, 9 if grade <= 3 else 20)
            product = a * b
            return Problem(
                f"□ × {b} = {product}입니다. □ 안에 알맞은 수를 쓰세요.\n\n                    (                 )",
                str(a),
                "실력",
                "곱셈을 나눗셈으로 바꾸어 생각합니다.",
                meta={"type": "multiplication_inverse", "factor": b, "product": product, "result": a},
            )
        divisor = r.randint(3, 9 if grade <= 3 else 20)
        quotient = r.randint(4, 15)
        remainder = r.randint(1, divisor - 1)
        total = divisor * quotient + remainder
        return Problem(
            f"{total}개를 한 묶음에 {divisor}개씩 묶으면 몇 묶음이 되고 몇 개가 남나요?\n\n                    (                 )",
            f"{quotient}묶음, {remainder}개",
            "실력",
            "전체 수를 묶음의 크기로 나누고 나머지를 해석합니다.",
            meta={"type": "division_remainder_context", "total": total, "divisor": divisor, "quotient": quotient, "remainder": remainder},
        )

    if group == "fraction_decimal":
        mode = i % 3
        if unit == "소수":
            scale = 10 if grade == 3 else 100
            left_n = r.randint(scale + 1, scale * 9 - 2)
            right_n = left_n + r.choice([-2, -1, 1, 2])
            left, right = left_n / scale, right_n / scale
            result = ">" if left_n > right_n else "<"
            return Problem(
                f"두 소수의 크기를 비교하여 ○ 안에 >, < 중 알맞은 것을 쓰세요.\n\n          {left:g}   ○   {right:g}",
                result,
                "실력",
                "같은 자리의 숫자끼리 차례로 비교합니다.",
                meta={"type": "decimal_compare", "left_scaled": left_n, "right_scaled": right_n, "scale": scale, "result": result},
            )
        if unit == "소수의 곱셈" and mode:
            factor_n = r.randint(12, 49)
            multiplier = r.randint(2, 9)
            product_n = factor_n * multiplier
            factor, product = factor_n / 10, product_n / 10
            if mode == 1:
                return Problem(
                    f"□ × {multiplier} = {product:g}입니다. □ 안에 알맞은 수를 쓰세요.\n\n                    (                 )",
                    f"{factor:g}",
                    "실력",
                    "곱셈을 거꾸로 생각하여 나눗셈으로 구합니다.",
                    meta={"type": "decimal_multiplication_inverse", "factor_scaled": factor_n, "scale": 10, "multiplier": multiplier, "product_scaled": product_n},
                )
            return Problem(
                f"리본 한 도막의 길이는 {factor:g} m입니다. 같은 리본 {multiplier}도막의 길이는 모두 몇 m인가요?",
                f"{product:g} m",
                "실력",
                "한 도막의 길이에 도막 수를 곱합니다.",
                meta={"type": "decimal_multiplication_context", "factor_scaled": factor_n, "scale": 10, "multiplier": multiplier, "product_scaled": product_n},
            )
        if unit == "소수의 나눗셈" and mode:
            divisor_n = r.randint(12, 49)
            quotient = r.randint(2, 9)
            dividend_n = divisor_n * quotient
            divisor, dividend = divisor_n / 10, dividend_n / 10
            if mode == 1:
                return Problem(
                    f"□ ÷ {divisor:g} = {quotient}입니다. □ 안에 알맞은 수를 쓰세요.\n\n                    (                 )",
                    f"{dividend:g}",
                    "실력",
                    "나눗셈을 곱셈으로 바꾸어 나누어지는 수를 구합니다.",
                    meta={"type": "decimal_division_inverse", "divisor_scaled": divisor_n, "scale": 10, "quotient": quotient, "dividend_scaled": dividend_n},
                )
            return Problem(
                f"주스 {dividend:g} L를 한 병에 {divisor:g} L씩 똑같이 나누어 담습니다. 모두 몇 병에 담을 수 있나요?",
                f"{quotient}병",
                "실력",
                "전체 양을 한 병에 담는 양으로 나눕니다.",
                meta={"type": "decimal_division_context", "divisor_scaled": divisor_n, "scale": 10, "quotient": quotient, "dividend_scaled": dividend_n},
            )
        if unit == "약분과 통분":
            denominator = r.choice([4, 5, 6, 8, 10])
            numerator = r.randint(1, denominator - 1)
            multiple = r.randint(2, 5)
            return Problem(
                f"{numerator}/{denominator} = □/{denominator * multiple}입니다. □ 안에 알맞은 수를 쓰세요.",
                str(numerator * multiple),
                "실력",
                "분모에 곱한 수를 분자에도 똑같이 곱합니다.",
                meta={"type": "equivalent_fraction_missing", "numerator": numerator, "denominator": denominator, "multiple": multiple, "result": numerator * multiple},
            )
        if "분수의 덧셈과 뺄셈" in unit and mode:
            denominator = r.choice([5, 7, 8, 9, 10, 12])
            first_n = r.randint(2, denominator - 2)
            second_n = r.randint(1, first_n - 1)
            if mode == 1:
                total_n = first_n + second_n
                return Problem(
                    f"□ + {second_n}/{denominator} = {total_n}/{denominator}입니다. □에 알맞은 분수를 쓰세요.",
                    f"{first_n}/{denominator}",
                    "실력",
                    "합에서 알고 있는 분수를 뺍니다.",
                    meta={"type": "fraction_addition_inverse", "first": [first_n, denominator], "second": [second_n, denominator], "total": [total_n, denominator]},
                )
            result = Fraction(first_n - second_n, denominator)
            return Problem(
                f"색종이 {first_n}/{denominator}장을 사용하려고 준비했다가 {second_n}/{denominator}장을 사용했습니다. 남은 양은 몇 장인가요?",
                f"{fmt_frac(result)}장",
                "실력",
                "준비한 양에서 사용한 양을 뺍니다.",
                meta={"type": "fraction_subtraction_context", "first": [first_n, denominator], "second": [second_n, denominator], "result": [result.numerator, result.denominator]},
            )
        if unit == "분수의 곱셈" and mode:
            fraction = Fraction(r.randint(1, 5), r.randint(2, 8))
            multiplier = r.randint(2, 6)
            product = fraction * multiplier
            return Problem(
                f"리본 한 도막의 길이는 {fmt_frac(fraction)} m입니다. 같은 리본 {multiplier}도막의 길이는 모두 몇 m인가요?",
                f"{fmt_frac(product)} m",
                "실력",
                "한 도막의 길이에 도막 수를 곱합니다.",
                meta={"type": "fraction_multiplication_context", "fraction": [fraction.numerator, fraction.denominator], "multiplier": multiplier, "result": [product.numerator, product.denominator]},
            )
        if unit == "분수의 나눗셈" and mode:
            divisor = r.randint(2, 6)
            quotient = Fraction(r.randint(1, 5), r.randint(2, 8))
            total = quotient * divisor
            return Problem(
                f"{fmt_frac(total)} L의 주스를 {divisor}명이 똑같이 나누어 마십니다. 한 명이 마시는 양은 몇 L인가요?",
                f"{fmt_frac(quotient)} L",
                "실력",
                "전체 양을 사람 수로 나눕니다.",
                meta={"type": "fraction_division_context", "total": [total.numerator, total.denominator], "divisor": divisor, "result": [quotient.numerator, quotient.denominator]},
            )
        if unit == "분수":
            denominator = r.randint(3, 12)
            left = r.randint(1, denominator - 2)
            right = r.randint(left + 1, denominator - 1)
            return Problem(
                f"두 분수의 크기를 비교하여 ○ 안에 >, < 중 알맞은 것을 쓰세요.\n\n          {left}/{denominator}   ○   {right}/{denominator}",
                "<",
                "실력",
                "분모가 같으면 분자가 큰 분수가 더 큽니다.",
                meta={"type": "fraction_compare", "left": [left, denominator], "right": [right, denominator], "result": "<"},
            )

    if group == "time_measurement" and unit == "달력보기":
        start_day = r.randint(1, 14)
        weeks = r.randint(2, 4)
        result = start_day + 7 * weeks
        return Problem(
            f"이번 달 {start_day}일부터 {weeks}주 뒤는 이번 달 며칠인가요?\n\n                    (                 )",
            f"{result}일",
            "실력",
            "1주는 7일이므로 주 수를 일수로 바꾸어 더합니다.",
            meta={"type": "calendar_offset", "start": start_day, "weeks": weeks, "result": result},
        )
    if group == "time_measurement" and unit in {"길이재기", "길이"}:
        first = r.randint(120, 480)
        difference = r.randint(25, 95)
        second = first + difference
        return Problem(
            f"가 끈은 {first} cm, 나 끈은 {second} cm입니다. 나 끈은 가 끈보다 몇 cm 더 긴가요?\n\n                    (                 )",
            f"{difference} cm",
            "실력",
            "두 길이를 같은 단위로 비교하여 차를 구합니다.",
            meta={"type": "length_compare", "first": first, "second": second, "difference": difference},
        )
    if group == "time_measurement" and unit == "들이와 무게":
        first = r.choice([1250, 1500, 1750, 2250])
        used = r.choice([250, 500, 750])
        result = first - used
        return Problem(
            f"물 {first} mL 중에서 {used} mL를 사용했습니다. 남은 물은 몇 L 몇 mL인가요?\n\n                    (                 )",
            f"{result // 1000} L {result % 1000} mL",
            "실력",
            "사용한 양을 뺀 뒤 L와 mL로 나타냅니다.",
            meta={"type": "capacity_subtract", "start": first, "used": used, "result": result},
        )

    if group == "plane_geometry" and unit == "각도" and i % 3 != 0:
        angle = r.choice([20, 25, 30, 35, 40, 45, 50, 55, 60, 65, 70])
        result = 90 - angle
        return Problem(
            f"두 각의 크기의 합은 90°입니다.\n한 각이 {angle}°일 때 다른 각은 몇 도인가요?\n\n                    (                 )",
            f"{result}°",
            "실력",
            "직각 90°에서 주어진 각의 크기를 뺍니다.",
            meta={"type": "angle_complement", "angle": angle, "result": result},
        )
    if group == "plane_geometry" and unit in {"도형", "평면도형", "삼각형", "사각형"}:
        choices = [("삼각형", 3), ("사각형", 4), ("오각형", 5), ("육각형", 6)]
        shape, vertices = choices[i % len(choices)]
        return Problem(
            "그림의 꼭짓점은 모두 몇 개인가요?\n\n                    (                 )",
            f"{vertices}개",
            "실력",
            "도형의 꼭짓점을 빠짐없이 셉니다.",
            visual={"type": "polygon", "shape": shape},
            meta={"type": "polygon_vertices", "shape": shape, "result": vertices},
        )
    if group == "plane_geometry" and unit == "다각형의 둘레와 넓이":
        width = r.randint(5, 15)
        height = r.randint(3, 12)
        perimeter = 2 * (width + height)
        return Problem(
            f"직사각형의 둘레가 {perimeter} cm이고 가로가 {width} cm입니다. 세로는 몇 cm인가요?\n\n                    (                 )",
            f"{height} cm",
            "실력",
            "둘레의 절반에서 가로 길이를 뺍니다.",
            meta={"type": "rectangle_missing_side", "width": width, "perimeter": perimeter, "result": height},
        )

    if group == "solid_geometry" and unit == "쌓기나무" and i % 3 != 0:
        cols, rows = r.choice([(3, 2), (4, 2), (3, 3)])
        layers = r.choice([2, 3])
        result = cols * rows * layers
        return Problem(
            f"그림과 같은 한 층을 똑같이 {layers}층 쌓았습니다.\n쌓기나무는 모두 몇 개인가요?",
            f"{result}개",
            "실력",
            "한 층의 개수에 층수를 곱합니다.",
            visual={"type": "blocks", "cols": cols, "rows": rows},
            meta={"type": "blocks_layers", "cols": cols, "rows": rows, "layers": layers, "result": result},
        )
    if group == "solid_geometry" and unit == "직육면체의 부피와 겉넓이":
        width, depth, volume = r.randint(2, 8), r.randint(2, 8), None
        height = r.randint(2, 8)
        volume = width * depth * height
        return Problem(
            f"직육면체의 부피가 {volume} cm³이고 가로가 {width} cm, 세로가 {depth} cm입니다. 높이는 몇 cm인가요?",
            f"{height} cm",
            "실력",
            "부피를 가로와 세로의 곱으로 나눕니다.",
            meta={"type": "cuboid_missing_height", "width": width, "depth": depth, "volume": volume, "result": height},
        )

    if group == "patterns_data" and unit == "규칙찾기":
        start, step = r.randint(2, 20), r.randint(2, 9)
        result = start + 2 * step
        return Problem(
            f"{start}, {start + step}, □, {start + 3 * step}, {start + 4 * step}의 규칙에서 □에 알맞은 수를 쓰세요.",
            str(result),
            "실력",
            "앞뒤 수의 차가 같은지 확인합니다.",
            meta={"type": "pattern_missing_middle", "start": start, "step": step, "result": result},
        )
    if group == "patterns_data" and unit == "평균과 가능성":
        average = r.randint(8, 20)
        known = [r.randint(5, 20) for _ in range(3)]
        missing = average * 4 - sum(known)
        if missing < 1:
            known = [average - 1, average, average + 1]
            missing = average
        return Problem(
            f"네 수 {known[0]}, {known[1]}, {known[2]}, □의 평균이 {average}입니다. □에 알맞은 수를 쓰세요.",
            str(missing),
            "실력",
            "평균에 자료 수를 곱해 전체 합을 구한 뒤 알려진 수의 합을 뺍니다.",
            meta={"type": "average_missing_value", "average": average, "known": known, "result": missing},
        )
    return None


def make_problem(grade, unit, r, i, difficulty="보통"):
    if difficulty == "어려움":
        skill_problem = ebs_skill_problem(grade, unit, r, i)
        if skill_problem is not None:
            return skill_problem
    if unit in {"1부터 9까지의 수", "두 자리의 수", "100까지의 수", "세 자리수", "네 자리수", "큰 수"}:
        return number_problem(grade, unit, r, i)
    if unit in {"덧셈과 뺄셈", "자연수의 덧셈", "자연수의 뺄셈", "혼합계산"}:
        return arithmetic_problem(grade, unit, r, i, difficulty)
    if unit in {"구구단 연습", "자연수의 곱셈", "자연수의 나눗셈"}:
        return multiply_divide_problem(grade, unit, r, i, difficulty)
    if "분수" in unit or unit == "약분과 통분":
        return fraction_problem(grade, unit, r, i)
    if unit == "소수" or "소수의" in unit:
        return decimal_problem(grade, unit, r, i)
    if unit in {"규칙찾기", "약수와 배수", "수의 범위와 어림하기", "비와 비율", "평균과 가능성", "여러가지의 그래프"}:
        return relation_data_problem(grade, unit, r, i)
    return measure_geometry_problem(grade, unit, r, i, difficulty)


def make_problem_for_difficulty(grade, unit, r, i, difficulty, composition="auto"):
    resolved_composition = resolve_composition(difficulty, composition)
    if resolved_composition == "basic":
        problem_index = 0
    elif unit in {"시계보기", "시각과 시간", "시간"}:
        problem_index = i
    elif difficulty == "쉬움":
        problem_index = i * 2
    elif difficulty == "어려움":
        problem_index = i
    else:
        problem_index = i
    problem = make_problem(grade, unit, r, problem_index, difficulty)
    if difficulty == "쉬움":
        problem.level = "기본"
    elif difficulty == "어려움":
        problem.level = "실력"
    elif problem.level == "개념":
        problem.level = "실력"
    profile = ebsmath_profile_for(grade, unit, difficulty)
    iscream = iscream_profile_for(grade, unit, difficulty, composition)
    metadata = dict(problem.meta or {})
    metadata["ebsmath"] = {
        "semester": profile["semester"],
        "area": profile["area"],
        "unit": profile["ebs_unit"],
        "profile_level": profile["profile_level"],
        "targets": profile["targets"],
    }
    metadata["iscream"] = {
        "mode": iscream["mode"],
        "allowed_counts": iscream["allowed_counts"],
        "type_policy": iscream["type_policy"],
        "answer_policy": iscream["answer_policy"],
        "repeat_policy": iscream["repeat_policy"],
    }
    problem.meta = metadata
    return problem


def set_cell_shading(cell, fill):
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), fill)
    cell._tc.get_or_add_tcPr().append(shd)


def set_cell_border(cell, color="AAB8C8", size="8"):
    tcPr = cell._tc.get_or_add_tcPr()
    borders = tcPr.first_child_found_in("w:tcBorders")
    if borders is None:
        borders = OxmlElement("w:tcBorders")
        tcPr.append(borders)
    for edge in ("top", "left", "bottom", "right"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), size)
        el.set(qn("w:color"), color)
        borders.append(el)


def set_font(run, size=10.5, bold=False, color=None):
    run.font.name = "Arial"
    run._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), "Apple SD Gothic Neo")
    run.font.size = Pt(size)
    run.bold = bold
    if color:
        run.font.color.rgb = RGBColor(*color)


def add_field(paragraph, field):
    run = paragraph.add_run()
    begin = OxmlElement("w:fldChar"); begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText"); instr.set(qn("xml:space"), "preserve"); instr.text = field
    end = OxmlElement("w:fldChar"); end.set(qn("w:fldCharType"), "end")
    run._r.extend([begin, instr, end])


def set_columns(section, count=2, space=500):
    sectPr = section._sectPr
    cols = sectPr.xpath("./w:cols")
    el = cols[0] if cols else OxmlElement("w:cols")
    if not cols:
        sectPr.append(el)
    el.set(qn("w:num"), str(count))
    el.set(qn("w:space"), str(space))


def configure_section(section):
    section.page_width, section.page_height = Cm(21), Cm(29.7)
    section.top_margin, section.bottom_margin = Cm(3.0), Cm(1.5)
    section.left_margin, section.right_margin = Cm(1.55), Cm(1.55)
    section.header_distance, section.footer_distance = Cm(0.65), Cm(0.65)
    set_columns(section, 2)


def build_header(section, grade, unit, label, difficulty, first=False):
    def populate(header, text, info=False):
        header.is_linked_to_previous = False
        p = header.paragraphs[0]
        p._element.getparent().remove(p._element)
        table = header.add_table(rows=1, cols=3, width=Cm(17.9))
        table.autofit = False
        widths = [Cm(3.0), Cm(10.8), Cm(4.1)]
        for c, w in zip(table.rows[0].cells, widths):
            c.width = w; c.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER; set_cell_border(c, "222222", "10")
        p = table.cell(0, 0).paragraphs[0]; p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        set_font(p.add_run("초등 수학"), 13, True)
        p = table.cell(0, 1).paragraphs[0]; p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        set_font(p.add_run(f"초등 > {grade}학년 > {unit}"), 11.5, False)
        p = table.cell(0, 2).paragraphs[0]; p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        set_font(p.add_run(text), 8.2 if info else 10.5, True)
        table.rows[0].height = Cm(2.05 if info else 1.8)

    if first:
        section.different_first_page_header_footer = True
        populate(section.header, f"{label} · {difficulty}")
        populate(section.first_page_header, f"난이도: {difficulty}\n날짜: __________\n점수: ____ / ____\n이름: __________", True)
    else:
        section.different_first_page_header_footer = False
        populate(section.header, f"{label} · {difficulty}")


def build_footer(section):
    def populate(footer):
        footer.is_linked_to_previous = False
        p = footer.paragraphs[0]; p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        set_font(p.add_run("- "), 9)
        add_field(p, "PAGE")
        set_font(p.add_run(" -"), 9)

    populate(section.footer)
    if section.different_first_page_header_footer:
        populate(section.first_page_footer)


def add_problem(doc, no, problem, image_path=None):
    table = doc.add_table(rows=1, cols=1)
    table.autofit = False
    table.columns[0].width = Cm(8.3)
    tbl_width = table._tbl.tblPr.first_child_found_in("w:tblW")
    if tbl_width is not None:
        tbl_width.set(qn("w:type"), "dxa")
        tbl_width.set(qn("w:w"), "4706")
    cell = table.cell(0, 0)
    cell.width = Cm(8.3)
    tcPr = cell._tc.get_or_add_tcPr()
    cant = OxmlElement("w:cantSplit"); table.rows[0]._tr.get_or_add_trPr().append(cant)
    mar = OxmlElement("w:tcMar")
    for edge, value in (("top","100"),("left","60"),("bottom","180"),("right","80")):
        e=OxmlElement(f"w:{edge}"); e.set(qn("w:w"),value); e.set(qn("w:type"),"dxa"); mar.append(e)
    tcPr.append(mar)
    p = cell.paragraphs[0]
    p.paragraph_format.space_after = Pt(4)
    badge = p.add_run(f" {problem.level} ")
    set_font(badge, 8.5, True)
    shd = OxmlElement("w:shd")
    badge_fill = {"기본": "E9F8ED", "개념": "EAF2FF", "실력": "FFF0D9"}.get(problem.level, "EAF2FF")
    shd.set(qn("w:fill"), badge_fill)
    badge._element.get_or_add_rPr().append(shd)
    p = cell.add_paragraph()
    p.paragraph_format.space_after = Pt(8); p.paragraph_format.line_spacing = 1.12
    set_font(p.add_run(f"{no}.  "), 11.5, True, (0, 55, 210))
    set_font(p.add_run(wrap_question_text(problem.question)), 10.7, False)
    if image_path:
        picture = cell.add_paragraph()
        picture.alignment = WD_ALIGN_PARAGRAPH.LEFT
        picture.paragraph_format.left_indent = Cm(0.55)
        picture.paragraph_format.space_before = Pt(2)
        picture.paragraph_format.space_after = Pt(4)
        picture.add_run().add_picture(str(image_path), width=Cm(5.1))
    p = cell.add_paragraph("\n")
    p.paragraph_format.space_after = Pt(5)
    set_font(p.runs[0], 9)

    # Keep every visual part of one problem together when Word balances columns.
    # Without these paragraph constraints, Word can leave the small level badge
    # at the bottom of one column and move the question body to the next column.
    problem_paragraphs = cell.paragraphs
    for index, paragraph in enumerate(problem_paragraphs):
        paragraph.paragraph_format.keep_together = True
        paragraph.paragraph_format.keep_with_next = index < len(problem_paragraphs) - 1
    doc.add_paragraph().paragraph_format.space_after = Pt(1)


def add_answer(doc, no, problem):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(7); p.paragraph_format.keep_together = True
    set_font(p.add_run(f"{no}. "), 10.5, True, (0, 55, 210))
    set_font(p.add_run(f"정답: {problem.answer}"), 10.5, True)
    if problem.work:
        p2 = doc.add_paragraph(); p2.paragraph_format.left_indent = Cm(0.55); p2.paragraph_format.space_after = Pt(8)
        set_font(p2.add_run(f"풀이: {problem.work}"), 9.2, False, (80, 80, 80))


def create_docx(grade, unit, count, output, seed, difficulty="보통", composition="auto"):
    if difficulty not in DIFFICULTIES:
        raise ValueError(f"지원하지 않는 난이도: {difficulty}")
    r = random.Random(seed)
    problems = [make_problem_for_difficulty(grade, unit, r, i, difficulty, composition) for i in range(count)]
    doc = Document()
    styles = doc.styles
    normal = styles["Normal"]
    normal.font.name = "Arial"; normal._element.rPr.rFonts.set(qn("w:eastAsia"), "Apple SD Gothic Neo"); normal.font.size = Pt(10.5)
    section = doc.sections[0]; configure_section(section); build_header(section, grade, unit, "문제지", difficulty, True); build_footer(section)
    with TemporaryDirectory(prefix="math-worksheet-") as tmp:
        tmp_dir = Path(tmp)
        for i, problem in enumerate(problems, 1):
            image_path = None
            if problem.visual:
                image_path = render_visual(problem.visual, tmp_dir / f"problem-{i}.png")
            add_problem(doc, i, problem, image_path)
        answer_section = doc.add_section(WD_SECTION.NEW_PAGE)
        configure_section(answer_section); build_header(answer_section, grade, unit, "정답지", difficulty, False); build_footer(answer_section)
        for i, problem in enumerate(problems, 1):
            if i == math.ceil(count / 2) + 1:
                doc.add_paragraph().add_run().add_break(WD_BREAK.COLUMN)
            add_answer(doc, i, problem)
    props = doc.core_properties
    props.title = f"초등 {grade}학년 {unit} {difficulty} {count}문제"
    props.subject = f"초등 수학 문제지와 정답지 · 난이도 {difficulty}"
    props.keywords = f"구성 {resolve_composition(difficulty, composition)}"
    props.author = "초등 수학 시험지 생성 스킬"
    output = Path(output); output.parent.mkdir(parents=True, exist_ok=True)
    doc.save(output)
    return output


def main():
    parser = argparse.ArgumentParser(description="초등 수학 DOCX 문제지 생성")
    parser.add_argument("--grade", type=int)
    parser.add_argument("--unit")
    parser.add_argument("--count", type=int, default=20)
    parser.add_argument("--difficulty", choices=DIFFICULTIES, default="보통")
    parser.add_argument("--composition", choices=COMPOSITIONS, default="auto")
    parser.add_argument("--seed", type=int, default=None)
    parser.add_argument("--output")
    parser.add_argument("--list-units", action="store_true")
    args = parser.parse_args()
    if args.list_units:
        for grade, units in UNITS.items():
            print(f"{grade}학년: " + ", ".join(units))
        return
    if args.grade not in UNITS:
        parser.error("--grade는 1~6이어야 합니다.")
    if args.unit not in UNITS[args.grade]:
        parser.error(f"{args.grade}학년 지원 단원이 아닙니다: {args.unit}")
    if not 1 <= args.count <= 100:
        parser.error("--count는 1~100이어야 합니다.")
    if not args.output or not args.output.lower().endswith(".docx"):
        parser.error("--output에 .docx 경로가 필요합니다.")
    path = create_docx(args.grade, args.unit, args.count, args.output, args.seed, args.difficulty, args.composition)
    print(path)


if __name__ == "__main__":
    main()
