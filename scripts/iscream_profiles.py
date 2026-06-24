#!/usr/bin/env python3
"""i-Scream AI 매일수학 공개 화면을 참고한 전 단원 구성 프로필."""

from __future__ import annotations

import argparse

from difficulty_contracts import group_for_unit
from ebsmath_profiles import EBS_PATHS


ALLOWED_COUNTS = (8, 12, 16, 20)
COMPOSITIONS = ("auto", "basic", "mixed")

GROUP_POLICIES = {
    "number": ("같은 수 개념을 수치만 바꾸어 반복", "읽기·자리값·비교·역추론을 섞기"),
    "add_subtract": ("같은 연산 형식을 수치만 바꾸어 반복", "직접 계산·빈칸·두 단계 문장제를 섞기"),
    "multiply_divide": ("같은 곱셈·나눗셈 형식을 반복", "직접 계산·역연산·몫과 나머지·문장제를 섞기"),
    "fraction_decimal": ("같은 분수·소수 계산 형식을 반복", "그림·직접 계산·비교·응용을 섞기"),
    "time_measurement": ("같은 눈금·단위 읽기 형식을 반복", "읽기·변환·전후 계산·비교를 섞기"),
    "plane_geometry": ("같은 도형 성질 또는 계산 형식을 반복", "이름·성질·미지값·이동 추론을 섞기"),
    "solid_geometry": ("같은 입체 성질 또는 계산 형식을 반복", "입체 이름·개수·여러 방향·미지값을 섞기"),
    "patterns_data": ("같은 규칙·자료 읽기 형식을 반복", "직접 읽기·빠진 값·역추론·자료 비교를 섞기"),
}


def resolve_composition(difficulty: str, composition: str = "auto") -> str:
    if composition not in COMPOSITIONS:
        raise ValueError(f"지원하지 않는 구성 방식: {composition}")
    if composition != "auto":
        return composition
    return "basic" if difficulty == "쉬움" else "mixed"


def profile_for(grade: int, unit: str, difficulty: str = "보통", composition: str = "auto") -> dict:
    if (grade, unit) not in EBS_PATHS:
        raise ValueError(f"지원하지 않는 학년·단원: {grade}학년 {unit}")
    group = group_for_unit(unit)
    mode = resolve_composition(difficulty, composition)
    basic_policy, mixed_policy = GROUP_POLICIES[group]
    answer_policy = "최종 답"
    if group == "multiply_divide":
        answer_policy = "곱셈은 최종 답, 나눗셈은 몫과 나머지"
    return {
        "mode": mode,
        "allowed_counts": ALLOWED_COUNTS,
        "type_policy": basic_policy if mode == "basic" else mixed_policy,
        "answer_policy": answer_policy,
        "repeat_policy": "같은 유형·난이도, 수치 변경" if mode == "basic" else "한 단원 안의 여러 유형 순환",
    }


def main():
    parser = argparse.ArgumentParser(description="i-Scream 참고 문제 구성 프로필 확인")
    parser.add_argument("--grade", type=int, required=True)
    parser.add_argument("--unit", required=True)
    parser.add_argument("--difficulty", choices=("쉬움", "보통", "어려움"), default="보통")
    parser.add_argument("--composition", choices=COMPOSITIONS, default="auto")
    args = parser.parse_args()
    profile = profile_for(args.grade, args.unit, args.difficulty, args.composition)
    print(f"구성: {profile['mode']}")
    print("권장 문항 수: " + ", ".join(map(str, profile["allowed_counts"])))
    print("유형 정책: " + profile["type_policy"])
    print("채점 정책: " + profile["answer_policy"])


if __name__ == "__main__":
    main()
