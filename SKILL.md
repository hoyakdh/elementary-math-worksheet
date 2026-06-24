---
name: elementary-math-worksheet
description: 대한민국 초등학교 1~6학년 수학 시험지를 학년, 단원, 문제 수, 난이도에 맞춰 생성하고, 문항 이해에 필요한 시계·도형·자·눈금·분수·그래프 그림과 문제지·정답지를 하나의 DOCX 파일로 제공한다. 사용자가 초등 수학 문제, 그림이 있는 수학 문제, 연산 학습지, 단원평가, 복습 시험지, 맞춤형 수학 프린트 또는 첨부된 모두매쓰 스타일의 Word 시험지를 요청할 때 사용한다.
---

# 초등 수학 시험지 생성

학년, 단원, 문제 수, 난이도를 순서대로 확인한 뒤 A4 DOCX 문제지와 정답지를 생성한다. 상세 단원 목록은 `references/curriculum.md`, 난이도 계약은 `references/difficulty.md`, 지면 규칙은 `references/design.md`를 따른다. 모든 학년·단원에서 EBSMath의 교과·난이도 프로필과 i-Scream AI 매일수학의 기본·혼합 구성 프로필을 함께 적용한다. 세부 기준은 `references/ebsmath-benchmark.md`, `references/iscream-benchmark.md`, `scripts/ebsmath_profiles.py`, `scripts/iscream_profiles.py`를 사용한다.

## 입력 확인

1. 사용자가 학년을 주지 않았다면 1~6학년 중 하나를 짧게 질문한다.
2. 학년을 알면 `references/curriculum.md`에서 그 학년의 단원만 제시하고 하나를 선택하게 한다.
3. 문제 수를 주지 않았다면 원하는 문제 수를 질문한다. 일반 기본값은 20문제, EBSMath형은 10문제, i-Scream형 기본 연산은 8문제, 혼합 연산은 20문제로 정한다.
4. 문제 수를 확인한 뒤 아래 안내를 그대로 포함해 난이도를 선택하게 한다.

   ```text
   원하는 난이도를 선택해 주세요.
   - 쉬움: 작은 수와 기본 개념 중심
   - 보통: 기본 문제와 개념 문제를 균형 있게 구성
   - 어려움: 큰 수, 여러 단계 계산과 응용 문제 중심

   기본값은 보통입니다.
   ```

5. 사용자가 기본값을 요청하면 `보통`으로 정한다.
6. 사용자가 `기본 연산` 또는 `혼합 연산`을 말하면 구성 방식으로 기록한다. 말하지 않으면 쉬움은 `basic`, 보통·어려움은 `mixed`를 자동 적용하고 추가 질문하지 않는다.
7. 선택된 값은 한 번만 확인한다. 이미 제공된 값을 다시 묻지 않는다.

## 생성

번들 Python과 `python-docx`를 사용한다. 시스템 Python이나 별도 패키지 설치를 사용하지 않는다.

```bash
PYTHON="/Users/dongho/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3"
"$PYTHON" scripts/create_worksheet.py \
  --grade 3 \
  --unit "자연수의 곱셈" \
  --count 20 \
  --difficulty "보통" \
  --composition mixed \
  --output "/absolute/path/초등3학년_자연수의곱셈_보통_20문제.docx"
```

재현 가능한 결과가 필요하면 `--seed`를 지정한다. 지원 단원 확인에는 다음을 사용한다.

```bash
"$PYTHON" scripts/create_worksheet.py --list-units
```

생성 전에 선택한 단원의 EBSMath 참고 경로와 출제 초점을 확인한다.

```bash
"$PYTHON" scripts/ebsmath_profiles.py \
  --grade 3 --unit "시간" --difficulty "어려움"

"$PYTHON" scripts/iscream_profiles.py \
  --grade 3 --unit "시간" --difficulty "어려움" --composition mixed
```

## 출제 원칙

- 선택한 학년과 단원을 벗어나는 선행 개념을 출제하지 않는다.
- 문항끼리 수치와 표현을 충분히 다르게 만든다.
- 계산 문제만 반복하지 말고 수 개념, 계산, 비교, 규칙, 실생활 적용을 단원 특성에 맞게 섞는다.
- 나눗셈 문항의 나머지는 제수보다 작게 만들고, 분수는 분모가 0이 되지 않게 한다.
- 답이 하나로 결정되는지 생성 단계에서 확인한다.
- 답과 풀이를 문제지 본문에 노출하지 않는다.
- 정답지에는 문항 번호와 정답을 모두 싣고, 필요한 문항에는 짧은 풀이를 덧붙인다.
- 외부 문제은행은 학습 목표와 유형 구성의 벤치마크로만 사용한다. 문항 문장, 수치, 그림, 해설을 복제하지 않는다.
- 생성된 모든 `Problem.meta`에 EBS 교과·난이도 정보와 i-Scream 기본/혼합 구성·문항 수·채점 정책을 기록한다.

## 난이도 적용

- 생성 전에 `references/difficulty.md`에서 선택 단원의 단원군과 난이도 계약을 확인한다.
- 난이도는 배지나 `level` 문자열이 아니라 수치 크기, 풀이 단계, 표현 복잡도, 적용 수준에 실제로 반영한다.
- 쉬움은 교육과정 범위의 하위 수치와 직접적인 1단계 문항 중심, 보통은 기본·개념 문항의 균형, 어려움은 교육과정 범위 안의 큰 수·여러 단계·비교·응용 문항 중심으로 구성한다.
- 어려움에서도 다음 학년의 개념을 도입하지 않는다. 수치 크기가 의미 없는 도형 단원은 성질 수, 조건 수, 공간 추론 단계로 난이도를 구분한다.
- 같은 시드의 쉬움·보통·어려움이 문항 배지만 달라지지 않게 한다. 난이도별 문제 유형과 핵심 수치가 실제로 달라야 한다.
- 쉬움은 `기본`, 보통은 `기본`과 `실력`을 혼합하고, 어려움은 `실력` 배지를 사용한다.
- `scripts/ebsmath_profiles.py`의 단원군별 `기본/실력` 출제 초점을 문제 유형 선택에 반영한다.
- `scripts/iscream_profiles.py`의 `basic`은 같은 유형을 수치만 바꾸어 반복하고, `mixed`는 한 단원 안의 여러 유형을 순환한다.
- 곱셈은 최종 답, 나눗셈은 몫과 나머지가 명확히 드러나게 정답을 기록한다.
- 생성기를 변경할 때는 모든 지원 단원이 난이도 계약에 연결되는지 검사하고 `tests/test_problem_math.py`를 실행한다.

## 시각 자료

- 그림을 읽어야 성립하는 문항에는 `scripts/visuals.py`로 시계, 분수 막대, 자 눈금, 들이 눈금, 각, 평면도형, 도형의 이동, 직사각형, 원, 막대그래프, 각기둥·각뿔, 직육면체, 원기둥·원뿔·구, 쌓기나무를 생성해 넣는다.
- 단순 계산처럼 그림이 이해에 도움이 되지 않는 문항에는 장식용 이미지를 넣지 않는다.
- 그림과 정답은 같은 수치 데이터에서 생성한다. 시계 바늘, 눈금, 길이, 각도, 분할 수를 서로 따로 작성하지 않는다.
- 수학적 정확성이 필요한 그림은 생성형 이미지 모델이나 웹 이미지 검색으로 만들지 않는다.
- 한 문항의 그림은 해당 문항 표 안에 배치하고, 2단 지면에서 가로 5.25cm 안에 들어가게 한다.
- 그림이 포함된 단원은 같은 그림 유형만 반복하지 말고 그림 읽기와 계산·비교·적용 문항을 섞는다.

## 지면과 파일

- `references/design.md`의 모두매쓰 스타일을 따른다.
- 문제지 뒤에 정답지를 새 페이지로 시작한다.
- 문제 본문 아래에는 공백뿐인 괄호형 답란을 넣지 않고 충분한 쓰기 여백만 둔다.
- 출력 파일은 `.docx`로만 제공한다. 사용자가 요청하지 않으면 내부 렌더 PNG나 PDF는 제공하지 않는다.
- 파일명에는 학년, 단원, 난이도, 문제 수를 포함한다.

## 검증

수학 정확성 회귀 검사를 먼저 실행한다.

```bash
"$PYTHON" -m unittest discover \
  -s /Users/dongho/.codex/skills/elementary-math-worksheet/tests -v
```

난이도 생성기를 변경했다면 `references/difficulty.md`의 전체 단원 합격 기준에 따라 난이도당 20문제와 30개 시드, 총 600문항을 표본 검사한다. 단원별 범위 위반과 선행 개념은 0건이어야 하며, 문제 유형 비율은 목표에서 ±5% 이내, 난이도 점수 중앙값은 `쉬움 < 보통 < 어려움`이어야 한다.

생성 후 반드시 구조 검사를 실행한다.

```bash
"$PYTHON" scripts/validate_worksheet.py "/absolute/path/result.docx" \
  --expected-count 20 --grade 3 --unit "자연수의 곱셈" --difficulty "보통"
```

시각 자료가 필요한 단원은 최소 이미지 수도 검사한다.

```bash
"$PYTHON" scripts/validate_worksheet.py "/absolute/path/result.docx" \
  --expected-count 20 --grade 3 --unit "시간" --difficulty "보통" --min-images 1
```

그 다음 documents 스킬의 `render_docx.py`로 모든 페이지를 PNG로 렌더하고 직접 확인한다.

```bash
env TMPDIR=/private/tmp "$PYTHON" \
  /Users/dongho/.codex/plugins/cache/openai-primary-runtime/documents/26.622.11653/skills/documents/render_docx.py \
  "/absolute/path/result.docx" --output_dir "/private/tmp/worksheet-render"
```

잘림, 겹침, 빈 페이지, 깨진 한글, 잘못된 페이지 구분, 문제 수 불일치가 있으면 수정하고 다시 렌더한다.

## 응답

완료 시 선택한 학년·단원·문제 수·난이도를 한 줄로 요약하고 최종 DOCX만 링크한다.
