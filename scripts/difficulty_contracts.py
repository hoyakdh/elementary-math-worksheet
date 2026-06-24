"""난이도 계약의 단원군 연결 정보."""

UNIT_GROUPS = {
    "number": {
        "1부터 9까지의 수", "두 자리의 수", "100까지의 수", "세 자리수", "네 자리수", "큰 수",
    },
    "add_subtract": {
        "덧셈과 뺄셈", "자연수의 덧셈", "자연수의 뺄셈", "혼합계산",
    },
    "multiply_divide": {
        "구구단 연습", "자연수의 곱셈", "자연수의 나눗셈",
    },
    "fraction_decimal": {
        "분수", "소수", "분수의 덧셈과 뺄셈", "약분과 통분", "분수의 곱셈",
        "분수의 나눗셈", "소수의 곱셈", "소수의 나눗셈",
    },
    "time_measurement": {
        "시계보기", "시각과 시간", "달력보기", "길이재기", "들이와 무게", "길이", "시간",
    },
    "plane_geometry": {
        "도형", "평면도형", "각도", "평면도형의 이동", "삼각형", "사각형",
        "다각형의 둘레와 넓이", "합동과 대칭", "원의 둘레와 넓이",
    },
    "solid_geometry": {
        "각기둥과 각뿔", "쌓기나무", "직육면체의 부피와 겉넓이", "원기둥, 원뿔, 구",
    },
    "patterns_data": {
        "규칙찾기", "약수와 배수", "수의 범위와 어림하기", "평균과 가능성",
        "비와 비율", "여러가지의 그래프",
    },
}


def group_for_unit(unit: str) -> str:
    matches = [group for group, units in UNIT_GROUPS.items() if unit in units]
    if len(matches) != 1:
        raise ValueError(f"단원은 정확히 한 난이도 계약에 연결되어야 합니다: {unit!r} -> {matches}")
    return matches[0]
