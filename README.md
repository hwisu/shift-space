# Shift Space

한글과 영어가 섞인 글을 오프라인으로 검사하는 Python 라이브러리와 명령줄 도구입니다. 한국어 조사와 띄어쓰기, 영어 철자와 문맥, 줄바꿈으로 끊긴 단어를 찾아 위치와 교정안을 반환합니다. 입력 파일은 수정하지 않습니다.

```text
🙂 Python를 배우고 API 를호출했다. Check teh speling.
   Python를 → Python을
                 API 를호출했다 → API를 호출했다
                                       teh → the
                                           speling → spelling
```

## 설치와 실행

Python 3.11 이상과 Git이 필요합니다. 처음 설치할 때 원본 사전과 규칙 패키지를 내려받습니다. 검사할 때는 네트워크나 API 키를 쓰지 않습니다.

```sh
python -m pip install 'git+https://github.com/hwisu/shift-space.git'
echo 'URL으로 접근해 speling을 확인했다.' | shift-space
shift-space --json --reading 'ACME=애크미' draft.txt
shift-space --lang ko --noun 다람쥐 draft.txt
shift-space --lang en --ignore projectname --fail-on-findings draft.txt
```

UTF-8 파일 여러 개와 표준 입력(`-`)을 받을 수 있습니다. 파일별로 어휘 빈도를 따로 계산합니다. `--json`은 각 제안의 경로, 줄 번호, 글자 위치, 규칙, 교정 전후 표현과 앞뒤 문맥을 반환합니다. 보고서에 원문 일부가 포함됩니다. 기본 종료 코드는 0이며 `--fail-on-findings`를 켜면 후보가 있을 때 1, 입력 오류가 있으면 2입니다.

## Python

```python
from shift_space import Checker, check

assert check("URL으로 이동한다.")[0]["after"] == "URL로"

checker = Checker(readings={"ACME": "애크미"})
lines = ["ACME을 소개한다.", "이 메", "모리가 필요하다."]
vocab = checker.document_vocabulary(lines)
assert checker.find(lines[0], vocabulary=vocab)[0]["after"] == "ACME를"
assert checker.find_boundary(lines[1], lines[2], vocabulary=vocab)[0]["after"] == "메모리가"
```

`find`의 `offset`은 입력 문자열에서 1부터 세는 유니코드 글자 위치입니다. CLI는 각 줄의 시작에서 셉니다. `find_boundary`는 두 블록을 `¶`로 연결한 문자열의 위치를 씁니다. 서식이 있는 문서는 호출하는 쪽에서 읽을 순서와 검사할 범위를 정하고, 코드나 표를 건너뛴 경계는 연결하지 마세요.

## 판단 기준과 한계

- `both`가 기본값입니다. 한영 혼용 규칙은 `URL`의 ‘엘’처럼 등록된 발음의 받침과 ㄹ 예외를 확인합니다. 발음을 모르는 약어에는 조사를 추측해 붙이지 않습니다. 표기가 같은 제품명과 수식 기호는 문맥을 확인하세요. 발음은 대소문자를 구분합니다.
- 한국어는 조사와 어미, 의존 명사, 어절의 빈도와 활용형을 비교합니다. 같은 글에서 명사에 서로 다른 조사가 네 가지 이상 붙으면 어절 내부의 드문 공백도 확인합니다.
- 영어는 사전 빈도, 관사와 반복어, OCR 혼동, 문서 안의 용례를 비교합니다. URL, 이메일, 인라인 코드와 명백한 파일명은 일부 검사에서 제외합니다. 문서 전체의 프로그래밍 언어나 마크다운 문법을 파싱하지는 않습니다.
- 추천 결과는 서로 겹치지 않습니다. 같은 위치에서는 혼용 문장에 대한 제안을 우선합니다. 인명, 전문 용어, 인용문, 여러 단으로 편집된 원고는 사람이 검토해야 합니다.

## 개발

```sh
python -m pip install -e .
python -m unittest discover -s tests
```

새 규칙은 짧은 오류 예문과 정상 대조 예문으로 검증합니다. 실제 도서와 교정 보고서는 테스트에 포함하지 않습니다.

MIT 라이선스입니다. [matchum](https://github.com/sjw0328/matchum)과 [pyspellchecker](https://github.com/barrust/pyspellchecker)의 원본 패키지에 의존합니다. 독립 문장 검사 모듈의 이력과 저작권 표기는 [NOTICE](NOTICE)에 있습니다.
