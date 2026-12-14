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

`find`의 `offset`은 입력 문자열에서 1부터 세는 유니코드 글자 위치입니다. CLI는 각 줄의 시작에서 셉니다. `find_boundary`는 두 블록을 `¶`로 연결한 문자열의 위치를 씁니다. 문단이 이어지는지 검토할 때는 아래처럼 원래의 문서 구조를 반영하세요.

- 읽는 순서대로 인접한 두 문단을 넘기면 문단 사이에서 끊긴 단어와 문장 모두를 확인합니다. `ko.continuation`과 `en.continuation`은 두 어절 사이에 공백을 남겨야 하는 경우입니다.
- 문장 길이, 받침과 다음 어절을 살펴 ‘프로그램¶이 멈추면’과 ‘프로그램¶이 책에서’를 구별합니다. 영어는 연결어가 없어도 앞뒤에 소문자 단어가 이어지고 마침표 등으로 문장이 끝나면 연결을 제안합니다. 원본에서 수식이 빠졌거나 두 열이 뒤섞였을 때도 같은 형태가 나타나므로 이 제안만으로 문단을 합치지 마세요.
- 두 문단 사이에 삽화나 코드 블록이 있으면 `find_boundary(left, right, interrupted=True)`로 호출하세요. 문장 연결을 제안하지 않고, 잘린 단어나 어미는 계속 검사합니다. 표나 목록 항목처럼 독립된 영역은 서로 비교하지 마세요.
- 후보를 적용할 때는 원문과 위치를 다시 확인하세요. 검사기는 서식이나 중간에 있는 요소를 옮기거나 삭제하지 않습니다.

## 판단 기준과 한계

- `both`가 기본값입니다. 한영 혼용 규칙은 `URL`의 ‘엘’처럼 등록된 발음의 받침과 ㄹ 예외를 확인합니다. 발음을 모르는 약어에는 조사를 추측해 붙이지 않습니다. 표기가 같은 제품명과 수식 기호는 문맥을 확인하세요. 발음은 대소문자를 구분합니다.
- 한국어는 조사와 어미, 의존 명사, 어절의 빈도와 활용형을 비교합니다. 같은 글에서 명사에 서로 다른 조사가 네 가지 이상 붙으면 어절 내부의 드문 공백도 확인합니다. 한 음절이 앞뒤 어디에 붙어야 할지 모호할 때는 다음 어절도 살핍니다. 예를 들어 ‘오늘 날 짜와’에서는 ‘날 짜와’를 먼저 고칩니다. ‘작성한 다 이어그램을’에서도 뒤쪽의 ‘다이어그램을’을 제안합니다. ‘작업한 다음 이 파일을’처럼 지시어가 오는 경우에는 ‘다음 이’를 붙이지 않습니다. ‘알 게 된다’와 ‘알 게 뭐야’는 다음 서술어로 구분합니다. 문장 부호 뒤의 공백을 검사할 때는 인용 조사도 확인합니다.
- ‘자세하 게’처럼 활용 어미가 떨어진 경우와 ‘고쳐야한다’처럼 보조 용언이 붙은 경우를 구분합니다. ‘할수있어야할까요’에서는 두 곳을 독립적으로 찾아 ‘할 수 있어야 할까요’로 제안합니다.
- 영어는 사전 빈도, 관사와 반복어, OCR 혼동, 문서 안의 용례를 비교합니다. 예를 들어 ‘butfer’가 ‘buffer’와 ‘butter’ 모두로 읽힐 때는 한쪽만 문서에 반복해 등장해야 추천합니다. 두 단어가 모두 나오면 보류합니다. OCR로 겹쳐 읽은 tt가 ft와 rt 두 가지로 해석되는 경우도 구별합니다. 예를 들어 같은 문서에서 shirt가 shift보다 세 배 이상 자주 쓰이고 오독한 shitt보다 다섯 배 이상 많이 등장하면 shirt를 제안합니다. 최소 다섯 번의 용례가 필요하며 양쪽의 근거가 비슷하면 보류합니다. URL, 이메일, 인라인 코드와 명백한 파일명은 일부 검사에서 제외합니다. 문서 전체의 프로그래밍 언어나 마크다운 문법을 파싱하지는 않습니다.
- 추천 결과는 서로 겹치지 않습니다. 같은 위치에서는 혼용 문장에 대한 제안을 우선합니다. 인명, 전문 용어, 인용문, 여러 단으로 편집된 원고는 사람이 검토해야 합니다.

## 개발

```sh
python -m pip install -e .
python -m unittest discover -s tests
```

새 규칙은 짧은 오류 예문과 정상 대조 예문으로 검증합니다. 실제 도서와 교정 보고서는 테스트에 포함하지 않습니다.

MIT 라이선스입니다. [matchum](https://github.com/sjw0328/matchum)과 [pyspellchecker](https://github.com/barrust/pyspellchecker)의 원본 패키지에 의존합니다. 독립 문장 검사 모듈의 이력과 저작권 표기는 [NOTICE](NOTICE)에 있습니다.
