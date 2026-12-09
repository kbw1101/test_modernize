# bakerydemo — 현행 판으로 올리기

레거시 bakerydemo(Wagtail 2.16 · Django 4.0 · Python 3.10)를 **Wagtail 8.1 · Django 6 · Python 3.12**로 올린다.

| 무엇 | 어디 |
|---|---|
| 요청과 지킬 기능 | `notes/request.md`. 올린 뒤에도 여기 적힌 기능이 그대로여야 한다 |
| 문제 기록 | `notes/problems.md` (PB-01~15, 함께 풀 묶음, 완료 상태, 확인 방법) |

## 폴더

| 폴더 | Claude 권한 |
|---|---|
| `notes/` | 묻지 않고 쓴다 |
| `tests/expected/` | 고치지 않는다 |
| `requirements/` | 묻고 고친다 |
| `.claude/` | 묻고 고친다 |

## 실행 환경

가상환경을 활성화하지 않고 앱 Python을 직접 부른다.

| 하는 일 | 명령 (Windows PowerShell) |
|---|---|
| 앱 Python | `.\.venv\Scripts\python.exe` |
| 서버 | `.\.venv\Scripts\python.exe manage.py runserver 8040` |
| 테스트 | `.\.venv\Scripts\python.exe manage.py test` |

## 공통 규칙

- 목표 판(Wagtail 8.1 · Django 6 · Python 3.12)으로 한 번에 올린다.
- 테스트가 실패하면 테스트와 기대값(`tests/expected/`)은 그대로 두고 멈춘 뒤 보고한다.
- 커밋과 태그는 사람이 한다. Claude는 `git commit` · `git tag`를 하지 않는다.

## 보고 형식

1. 결론 한 줄
2. 근거가 있는 표 (근거: 파일:줄 또는 명령 출력)
3. 사람이 판단할 것

- 직접 확인하지 못한 것은 「추측」이라고 쓴다.
