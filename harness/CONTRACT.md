# 검증 기준 — bakerydemo를 Wagtail 8.1 · Django 6 · Python 3.12로 올리기

- 검증 기준 = 올리기 전과 후에 바뀌면 안 되는 기능, 「다 올렸다」고 볼 조건, 고쳐도 되는 파일과 고치면 안 되는 파일의 목록이다.
- 요청: `notes/request.md` · 지킬 기능 체크리스트: `notes/keep.md` · 문제 기록: `notes/problems.md` · 규칙: `CLAUDE.md`
- 테스트가 「맞다」고 볼 값(기대값)은 **2022년 원본이 실제로 낸 출력**이다. 원본이란 다음 세 가지를 갖춘 상태를 말한다.
  - 코드: `legacy-start` 태그의 코드
  - 환경: 원본 가상환경 `.venv`(Python 3.10.22, `..\setup\lock-2022.txt`)
  - 데이터: 원본 데이터
- 기대값은 `tests/expected/`에 있고 Claude는 고치지 않는다. 업무 규칙으로 계산하거나 손으로 적은 값, 올린 뒤의 코드가 낸 값은 기대값이 아니다.
- 〔미정〕은 아직 정하지 않은 것이다. 정하기 전에는 그 줄로 「됐다」를 판정하지 않는다.

| 이 문서의 절 | 채우는 때 | 채우는 사람 |
|---|---|---|
| 목표 · 완료 기준 · 변경 범위 | 지금 (올리기 전) | Claude가 쓰고 사람이 정한다 |
| 유지할 기능 표의 「기대값」 칸 | 원본 출력을 뜰 때 | 사람 (`tests/expected/`는 Claude가 쓰지 않는다) |
| 유지할 기능 표의 「테스트」 칸 · 완료 기준의 테스트 개수 N | 기능 중심 테스트 (`feature-tests`) | Claude (사람이 확인) |

## 목표

| | 원본 (지금) | 목표 | 확인 명령 |
|---|---|---|---|
| Python | 3.10.22 (`.venv`) | 3.12.x (kit은 3.12.16을 준비해 둠, `..\setup\kit.json`) | `<새 Python> --version` |
| Django | 4.0.10 | 6.0.x | `py -3.15 ..\setup\kituv.py pip list -p <새 가상환경>` |
| Wagtail | 2.16.3 | 8.1.x | 같은 명령 |
| 방법 | — | 목표 판으로 한 번에 올린다 (`CLAUDE.md` 「공통 규칙」) | — |

- 새 가상환경의 경로: 〔미정〕. 원본 `.venv`는 기대값을 뜨고 비교하는 데 계속 쓰므로 그대로 둔다(「변경 범위」).
- 올린 앱이 쓸 DB: 〔미정〕. 원본 DB `bakerydemodb`는 그대로 둔다(「변경 범위」).

## 유지할 기능

`notes/request.md`의 여덟 줄을 그대로 옮겼다. 줄마다 자세한 동작은 `notes/keep.md`의 해당 절에 있다. keep.md의 **[추가]** 항목(갤러리 · sitemap · 문서 다운로드 등)을 여기에 넣을지는 〔미정〕이다.

| 번호 | 유지할 기능 (request.md 그대로) | keep.md | 관련 문제 (problems.md) | 기대값 (`tests/expected/`) | 테스트 |
|---|---|---|---|---|---|
| K1 | 메뉴: 홈과 위 메뉴로 모든 화면에 간다. 좁은 화면에서는 ☰ 단추로 메뉴가 열린다 | §0 | PB-03 | | |
| K2 | 블로그: 글 목록의 순서가 그대로이고, 태그를 누르면 그 태그의 글만 남는다 | §2 | PB-12 | | |
| K3 | 빵: 빵마다 원산지와 종류가 보인다 | §3 | PB-14 | | |
| K4 | 매장: 영업시간과 영업 상태 문구가 보인다 | §4 | — | | |
| K5 | 검색: 검색하면 맞는 글 · 빵 · 매장이 나온다 | §5 | PB-06 · PB-07 | | |
| K6 | 문의: 문의를 보내면 감사 화면이 뜬다 | §6 | PB-13 | | |
| K7 | 외부 연동 API: `/api/v2/pages/` 응답의 항목 이름과 값이 그대로다 | §8 | PB-15 | | |
| K8 | 데이터: DB의 페이지와 이미지가 그대로다 | §9 | PB-10 · PB-11 · PB-14 | | |

- 모든 화면에 걸리는 문제(PB-01 · PB-02 · PB-04 · PB-05 · PB-08 · PB-09)는 특정 기능 한 줄에 묶지 않았다. 이 문제들이 풀렸는지는 아래 완료 기준 D1 · D2로 본다.

## 완료 기준

아래가 모두 참이면 「다 올렸다」고 본다. 하나라도 확인하지 못했으면 「됐다」고 보고하지 않고 「추측」으로 남긴다.

| 번호 | 완료 기준 | 확인 방법 (명령과 기대 출력) |
|---|---|---|
| D1 | 새 가상환경이 목표 판이다 | `<새 Python> --version` → `Python 3.12.x` · `py -3.15 ..\setup\kituv.py pip list -p <새 가상환경>` → `django 6.0.x`, `wagtail 8.1.x` · `pip check` → `All installed packages are compatible` |
| D2 | 새 환경에서 Django 점검이 깨끗하다 | `<새 Python> manage.py check` → `System check identified no issues` · `<새 Python> manage.py makemigrations --check --dry-run` → `No changes detected` |
| D3 | 유지할 기능 테스트가 **원본 환경에서** 통과한다. 이로써 기대값이 원본 출력임을 확인한다 | `.\.venv\Scripts\python.exe manage.py test` → `Ran N tests` · `OK`. **N은 〔미정〕(기능 중심 테스트 뒤에 정한다). `Ran 0 tests`는 실패로 본다** |
| D4 | 같은 테스트가 **새 환경에서** 통과한다 | `<새 Python> manage.py test` → `Ran N tests` · `OK`. N은 D3과 같다 |
| D5 | 테스트와 기대값이 베이스라인 뒤로 그대로다 | `git diff --exit-code <베이스라인 커밋> -- tests/` → 출력 없음(종료 코드 0). 베이스라인 커밋은 〔미정〕(테스트와 기대값을 사람이 커밋한 뒤 정한다) |
| D6 | 원본이 그대로다 | `py -3.15 ..\setup\kituv.py pip list -p .venv`의 판이 `..\setup\lock-2022.txt`와 같다 · `Get-FileHash bakerydemodb`가 올리기 전에 적어 둔 값과 같다 |
| D7 | 고른 문제가 풀렸다 | `notes/problems.md`에서 올리기로 고른 문제마다 「완료 상태」를 그 절의 「확인 방법」으로 하나씩 짚는다 |

## 변경 범위

| 구분 | 파일 | 비고 |
|---|---|---|
| 고칠 파일 | `bakerydemo/` 아래 앱 코드 · 설정 · 템플릿 · 관리 명령 | 문제 기록(PB-02 · PB-05 · PB-06 · PB-09 등)의 근거 줄이 있는 곳 |
| 고칠 파일 (조심) | `bakerydemo/*/migrations/` 중 옛 모듈을 import하는 파일 | PB-02. 이미 적용된 마이그레이션의 **import만** 고치고, 동작(operations)은 바꾸지 않는다 |
| 고칠 파일 (조심) | `bakerydemo/base/fixtures/bakerydemo.json` | PB-10. 페이지 · 이미지의 내용은 그대로 두고, 스키마에 맞추는 필드만 고친다 (K8) |
| 고칠 파일 (묻고) | `requirements/` | `CLAUDE.md` 「폴더」 |
| 고칠 파일 | `Dockerfile` · `runtime.txt` · `docker-entrypoint.sh` · `app.json` · `.travis.yml` | PB-01 · PB-08 |
| 고치지 않을 파일 | `tests/expected/` | `CLAUDE.md` 「폴더」. 원본 출력이다 |
| 고치지 않을 파일 | `tests/` (베이스라인 커밋 뒤) | 테스트가 실패하면 테스트와 기대값은 두고 멈춘다 (`CLAUDE.md` 「공통 규칙」) |
| 고치지 않을 파일 | `.venv/` · `bakerydemodb` · `bakerydemo/media/original_images/` | 원본 환경 · 원본 데이터 (D3 · D6) |
| 고치지 않을 파일 | `notes/request.md` · `harness/CONTRACT.md` 「유지할 기능」의 기능 문장 | 요청 자체 |
| 고치지 않을 파일 | `..\setup\` (저장소 밖) | 셋업 도구 |
| 고치지 않을 파일 (묻고) | `.claude/` | `CLAUDE.md` 「폴더」 |

## 하지 말 것

- 기대값을 Claude가 만들거나 고치기. 업무 규칙으로 계산하거나 올린 뒤의 출력으로 기대값을 채우는 것도 포함한다.
- 원본 `.venv`에 패키지를 설치하거나 올리기. 원본 DB `bakerydemodb`에 `migrate` · `load_initial_data` · 서버 실행하기. 원본 DB에 서버를 띄우면 검색어 기록과 문의 제출이 DB에 써진다(`search/views.py:38-41`, `base/models.py:342`).
- 커밋 · 태그. 사람이 한다(`CLAUDE.md` 「공통 규칙」).
