# Elementary Math Worksheet Skill

대한민국 초등학교 1~6학년 교육과정에 맞춘 수학 문제지와 정답지를 DOCX로 생성하는 Codex 스킬입니다.

학년, 단원, 문제 수, 난이도를 입력받아 계산·개념·비교·규칙·실생활 적용 문제를 구성합니다. 문항에 필요한 시계, 분수 막대, 눈금, 도형, 그래프 등의 시각 자료도 함께 생성합니다.

## 설치

이 저장소를 Codex 스킬 디렉터리에 복제합니다.

```bash
git clone https://github.com/hoyakdh/elementary-math-worksheet.git \
  ~/.codex/skills/elementary-math-worksheet
```

Codex를 다시 시작한 뒤 `elementary-math-worksheet` 스킬을 사용해 문제지 생성을 요청합니다.

## 주요 구성

- `SKILL.md`: 스킬 동작과 검증 절차
- `references/`: 교육과정, 난이도, 지면 구성 기준
- `scripts/`: 문제 생성기, 시각 자료 생성기, 결과 검증기
- `tests/`: 수학적 정확성과 메타데이터 회귀 검사

## 테스트

`python-docx`와 Pillow가 설치된 Python 환경에서 실행합니다.

```bash
python -m unittest discover -s tests -v
```

생성 및 검증 명령은 [SKILL.md](SKILL.md)를 참고하세요.

