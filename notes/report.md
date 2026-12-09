# 전후 비교 보고 — 완료 조건 확인 (2026-12-09)

**결론: 코드는 목표 판에 올라갔고, 새 환경에서 기능 테스트 54개가 모두 통과한다. 그러나 완료 조건은 아직 다 채워지지 않았다.**
- 실제 DB(`bakerydemodb`)를 아직 올리지 않았다.
- 지금 테스트를 원본 환경에서 돌리면 2개가 실패한다.
- 테스트 베이스라인 태그가 없다.

- 이 보고는 확인만 했다. 앱 · 테스트 · DB는 고치지 않았다.
- 원본 = 태그 `legacy-start`의 코드 + `.venv`(Python 3.10) + `tests/expected/`(원본이 낸 출력). 지금 = HEAD `483b42e` + `.venv312`(Python 3.12).
- 기준: `notes/request.md`, `notes/keep.md`, `tests/expected/`. **`notes/decisions.md`는 없다**(`Test-Path notes\decisions.md` → `False`). 그래서 사람이 내린 판단은 이 대화에서 정한 것과 `notes/keep.md` §5 · §8에 적힌 것을 따랐다.
- 「달라짐」 칸의 표시:
  - **유저 화면 다름**: 유저가 보는 결과가 원본과 다르다.
  - **유저 화면 같음**: 내부만 바뀌었다.
  - **확인 못 함**: 직접 볼 방법을 함께 적었다.

## 실행한 명령

| 번호 | 명령 (bakerydemo 폴더, PowerShell) | 출력 요약 |
|---|---|---|
| C1 | `.\.venv\Scripts\python.exe --version` · `.\.venv312\Scripts\python.exe --version` | `Python 3.10.22` · `Python 3.12.16` |
| C2 | `py -3.15 ..\setup\kituv.py pip list -p .venv` · `… -p .venv312` | 아래 「1. 판」 표 |
| C3 | `py -3.15 ..\setup\kituv.py pip check -p .venv312` | `All installed packages are compatible` |
| C4 | `.\.venv312\Scripts\python.exe manage.py test -v 2` | `Ran 54 tests in 8.563s` · `OK`. `... ok` 54줄, skip 0 |
| C5 | 원본 환경 실행: `git archive legacy-start bakerydemo manage.py`와 `git archive HEAD tests`를 임시 폴더에 풀고(저장소 밖), 그 폴더에서 `.venv\Scripts\python.exe manage.py test -v 2` | `Ran 54 tests in 17.379s` · `FAILED (failures=2)`: `test_s5_02_search_labels`, `test_s8_02_api_query_params` |
| C6 | `Select-String "skip\|expectedFailure\|@unittest" tests\*.py` · `def test_` 개수 · `self.check(` 개수 | 건너뛰기 표시 0 · 54 · 54 |
| C7 | `tests/` 파일 해시를 올리기 시작 전(0단계)에 떠 둔 목록과 비교 | 기대값 54개는 모두 같음. 다른 파일: `tests/support.py`, `tests/test_keep.py` |
| C8 | `grep -n "accepted=" tests/test_keep.py` | `536: … accepted={"bread": without_rye_bread_bagel}` · `671: … accepted={"/api/v2/pages/?search=bread": api_search_without_bagel}` |
| C9 | 실제 DB를 읽기 전용(`file:bakerydemodb?mode=ro`)으로 세기 · `Get-FileHash bakerydemodb` | 페이지 31 · 이미지 37 · 컬렉션 4. 해시 `0C948986…E52D`, 올리기 전과 같음 |
| C10 | `.\.venv312\Scripts\python.exe manage.py showmigrations` (실제 DB를 읽기만 함) | `[ ]` 62개 · `[X]` 148개 |
| C11 | `legacy-start`와 지금의 fixture를 객체 단위로 비교(Python) | 객체 252 = 252. 다른 필드는 아래 「4. 데이터」 표 |
| C12 | 옛 마이그레이션 8개: 원본에서 `wagtail.core.` → `wagtail.`만 바꾼 결과의 해시와 지금 파일의 해시를 비교 | 8개 모두 같음(이름만 바뀜). 새 파일 2개 |
| C13 | `Get-FileHash`: `.venv`의 `wagtailfontawesome/css/fontawesome.css`와 앱의 `bakerydemo/static/wagtailfontawesome/css/fontawesome.css` | `True` (같은 파일) |
| C14 | `git log --oneline --decorate -6` · `git status --short` · `git show --stat 483b42e` | 아래 「5. 커밋」 표 |

## 1. 판

| 항목 | 원본 | 지금 | 목표 | 판정 | 근거 |
|---|---|---|---|---|---|
| Python | 3.10.22 | 3.12.16 | 3.12 | 맞음 | C1 |
| Django | 4.0.10 | 6.0.11 | 6.x | 맞음 | C2 |
| Wagtail | 2.16.3 | **8.1** (8.1.0) | 8.1 | 맞음. 키트 기준일(2026-12-05) 때문에 8.1.1은 받지 않았다 | C2 · `..\setup\kit.json` `exclude_newer` |
| django-debug-toolbar | 3.8.1 | 8.0.0 | Django 6 지원판 | 맞음 | C2 |
| wagtailfontawesome | 1.1.4 | 없음 | — | 뺐다. 같은 CSS를 앱 안에 두었다(C13) | C2 · C13 |
| 하위 패키지 | DRF 3.15.1 · taggit 2.1.0 · modelcluster 5.3 · treebeard 4.7.1 · Willow 1.4.1 · Pillow 9.5.0 | DRF 3.18.3 · taggit 6.1.0 · modelcluster 6.5.1 · treebeard 5.3.1 · Willow 1.12.0 · Pillow 13.0.0 · modelsearch 1.3.2(새로 추가) | Wagtail 8.1 요구 범위 | 맞음 | C2 · C3 |
| 운영용 패키지 (`requirements/production.txt`) | elasticsearch 5.5.3 등 | **바꾸지 않음** | — | 범위 밖으로 남음(PB-08) | `git diff legacy-start HEAD -- requirements/production.txt` 출력 없음 |

## 2. 기능 중심 테스트

| 항목 | 고정할 때 (기대값을 뜰 때) | 지금 | 판정 | 근거 |
|---|---|---|---|---|
| 테스트 수 | 54 | 54 | 줄지 않음 | C4 · C6 |
| 건너뛴 테스트 (skip · expectedFailure) | 0 | 0 | 없음 | C4 · C6 |
| 기대값 파일 | 54개 | 54개, 내용 같음 | 그대로 | C7 |
| 새 환경 (`.venv312` + 지금 코드) | — | `Ran 54 tests` · `OK` | 통과 | C4 |
| 원본 환경 (`.venv` + `legacy-start` 코드 + 지금 테스트) | 54개 통과(기대값을 뜰 때 세 번 돌림) | **`FAILED (failures=2)`** | **CONTRACT D3 「원본 환경에서 통과」를 지금은 채우지 못함** | C5 |
| 비교 범위 | 54개 테스트의 모든 키 | **2개 키에서 좁아짐.** `s5_02`의 `"bread"`는 원본 결과에서 "Bread Bagel"을 빼고 비교한다. `s8_02`의 `?search=bread`는 #39를 빼고, 순서 대신 id 순으로 비교한다 | 사람이 정한 범위 안 (keep.md §5) | C7 · C8 |

- 원본 환경 실패 2개의 원인은 하나다. 비교에서 Bagel을 빼도록 바꿨는데, 원본은 Bagel을 여전히 내기 때문이다. C5의 diff: `+ "Bread Bagel"`, `- "total_count": 5` / `+ "total_count": 6`, `+ "id": 39 … "slug": "bagel"`.
- 기대값을 뜬 뒤 테스트 쪽에서 바뀐 것은 둘이다.
  - `s8_01`: JSON이 아닌 응답에서 멈추지 않고 diff를 보이게 했다. 비교 범위는 같다.
  - `check(accepted=…)`: 위 두 키에만 쓴다.
- 테스트가 버그를 잡는지도 따로 확인했다. 줄마다 버그를 하나 넣었고 54/54를 잡았다(`C:\Temp\claude\s\228400318376\scratchpad\mutants.json`, 원본 환경 기준).

## 3. 화면 — keep.md 줄마다

- 「원본」 = C5의 결과(원본 환경 + 지금 테스트). 「지금」 = C4의 결과.
- 테스트는 유저가 보는 글 · 순서 · 링크 · 그림 크기를 기대값과 비교한다.

| keep.md | 테스트 | 원본 | 지금 | 달라짐 | 확인하지 못한 부분 · 직접 보는 방법 |
|---|---|---|---|---|---|
| §0 로고 → `/` | s0_01 | ok | ok | 유저 화면 같음 | — |
| §0 위 메뉴 순서 · 공개 페이지만 | s0_02 | ok | ok | 유저 화면 같음 | — |
| §0 섹션 메뉴 강조 | s0_03 | ok | ok | 유저 화면 같음 (강조 class) | 강조 **색**은 CSS라 확인 못 함 → 브라우저에서 `/breads/bagel/`을 열어 Breads 메뉴 색을 본다 |
| §0 드롭다운 | s0_04 | ok | ok | 유저 화면 같음 | 펼침 동작은 확인 못 함 → 관리자에서 하위 페이지에 「메뉴에 표시」를 켜고 브라우저로 본다 |
| §0 ☰ 단추 | s0_05 | ok | ok | 유저 화면 같음 (단추 글자, jQuery · Bootstrap JS가 실림) | 열고 닫기는 확인 못 함 → 브라우저 창 폭을 768px 아래로 줄이고 ☰를 누른다 |
| §0 헤더 검색 `/search?q=` | s0_06 | ok | ok | 유저 화면 같음 (301 → `/search/?q=`) | — |
| §0 경로 표시 | s0_07 | ok | ok | 유저 화면 같음 | 홈 **아이콘**(Font Awesome) 모양은 확인 못 함 → 브라우저에서 `/breads/`의 경로 표시 첫 칸을 본다. CSS 파일은 원본과 같다(C13) |
| §0 푸터 링크 · 문구 | s0_08 | ok | ok | 유저 화면 같음 | 아이콘 모양은 위와 같다 |
| §0 안내 메시지 | s0_09 | ok | ok | 유저 화면 같음 | — |
| §0 404 · 500 | s0_10 | ok | ok | 유저 화면 같음 | — |
| §0 StreamField 블록 5종 | s0_11 | ok | ok | 유저 화면 같음 | 임베드는 가짜 공급자로만 확인했다 → 관리자에서 본문에 YouTube 주소를 넣고 브라우저로 본다(인터넷 필요) |
| §1 히어로 (1920×600 요청, CTA) | s1_01 | ok | ok | 유저 화면 같음 (크기 · 글 · 링크) | 그림 **화질**은 확인 못 함 (gap F2: JPEG 기본 화질 85 → 76) → 두 서버에서 같은 그림 주소를 열어 파일 크기와 눈으로 비교한다 |
| §1 프로모션 200×200 | s1_02 | ok | ok | 유저 화면 같음 | 화질은 위와 같다 |
| §1 추천 섹션 4 · 3 · 6개 | s1_03 | ok | ok | 유저 화면 같음 | — |
| §1 홈 본문 | s1_04 | ok | ok | 유저 화면 같음 | — |
| §2 블로그 목록 순서 · 850×450 · 작성자 | s2_01 | ok | ok | 유저 화면 같음 | 화질은 §1과 같다 |
| §2 태그 목록 (중복 없이, 정렬) | s2_02 | ok | ok | 유저 화면 같음 | — |
| §2 태그로 거르기 · "Viewing all…" | s2_03 | ok | ok | 유저 화면 같음 (원본 버그인 빈 제목과 트리 순서도 같음) | — |
| §2 태그 리다이렉트 | s2_04 | ok | ok | 유저 화면 같음 | — |
| §2 "Oh, snap." | s2_05 | ok | ok | 유저 화면 같음 | — |
| §2 글 상세 · 아바타 50×50 · 태그 버튼 | s2_06 | ok | ok | 유저 화면 같음 | — |
| §2 글 6개 URL | s2_07 | ok | ok | 유저 화면 같음 | — |
| §3 빵 목록 순서 · 12개 · `?page=` | s3_01 | ok | ok | 유저 화면 같음 | — |
| §3 쪽 이동 링크 | s3_02 | ok | ok | 유저 화면 같음 (원본 버그 `?page=&page=2`도 같음) | — |
| §3 Origin · Type · Ingredients | s3_03 | ok | ok | 유저 화면 같음 | — |
| §3 그림 폭 500, 위치 바뀜 | s3_04 | ok | ok | 유저 화면 같음 (두 자리 · 크기) | 화면 폭에 따른 **위치**는 확인 못 함 → 브라우저 폭을 992px 위아래로 바꿔 본다 |
| §3 빵 11개 URL | s3_05 | ok | ok | 유저 화면 같음 | — |
| §4 매장 목록 알파벳순 | s4_01 | ok | ok | 유저 화면 같음 | — |
| §4 영업 상태 문구 | s4_02 | ok | ok | 유저 화면 같음 (시각 고정. TUES/THUR 원본 버그도 같음) | — |
| §4 영업시간 · Closed · `<time>` | s4_03 | ok | ok | 유저 화면 같음 | — |
| §4 주소 줄바꿈 | s4_04 | ok | ok | 유저 화면 같음 | — |
| §4 지도 (좌표, 확대 15, 스크롤 꺼짐) | s4_05 | ok | ok | 유저 화면 같음 (지도에 넘기는 값) | 지도가 실제로 그려지는지는 확인 못 함 → 브라우저에서 `/locations/reykjavik/`를 연다(인터넷과 API 키 필요) |
| §4 매장 6곳 URL | s4_06 | ok | ok | 유저 화면 같음 | — |
| §5 검색 대상 · 공개 페이지만 | s5_01 | ok | ok | 유저 화면 같음 (yeast · Laugavegur · sugar · Bagel · Contact · Gallery) | 다른 검색어는 확인 못 함 (gap C8: 검색 엔진이 modelsearch로 바뀜) → 두 서버에서 자주 쓰는 검색어로 결과를 비교한다 |
| §5 결과 꼬리표 ("Bread"는 콜론 없음) | s5_02 | **FAIL** (C5) | ok | **유저 화면 다름**: "bread" 검색에서 **Bagel이 빠졌다** (6 → 5개). 원본 버그(이미지 #39 → 페이지 #39)가 없어진 것. 꼬리표 자체는 같다 | 사람이 받아들임 (keep.md §5) |
| §5 링크 · search_description | s5_03 | ok | ok | 유저 화면 같음 (`|safe` 원본 버그도 같음) | — |
| §5 결과 없음 · 검색어 없음 문구 | s5_04 | ok | ok | 유저 화면 같음 | — |
| §5 한 쪽 10개 | s5_05 | ok | ok | 유저 화면 같음 | — |
| §5 검색어 조회수 기록 | s5_06 | ok | ok | 유저 화면 같음 (테스트 DB) | 실제 DB의 기존 기록 4건은 아직 옮기지 않음 → 「4. 데이터」 |
| §6 문의 항목 5개 · `*` · 오류 | s6_01 | ok | ok | 유저 화면 같음 | — |
| §6 CSRF와 감사 화면 | s6_02 | ok | ok | 유저 화면 같음 | — |
| §6 제출 저장 · 메일 | s6_03 | ok | ok | 유저 화면 같음 (테스트용 메일함) | 실제 발송은 확인 못 함 → 새 서버에서 문의를 보내고 콘솔에 메일이 찍히는지 본다(`settings/dev.py`는 console backend) |
| §7 갤러리 285×200 | s7_01 | ok | ok | 유저 화면 같음 | 화질은 §1과 같다 |
| §7 소개 | s7_02 | ok | ok | 유저 화면 같음 | — |
| §8 `/api/v2/pages/` 키 · 구조 · 값 | s8_01 | ok | ok | 같음 | — |
| §8 쿼리 파라미터 | s8_02 | **FAIL** (C5) | ok | **유저 화면 다름 (API 사용자)**: `?search=bread` 결과가 6 → 5개이고 순서는 새 검색 순위. `?order=`의 같은 값 순서는 원본과 같다(`bakerydemo/api.py` `StableOrderingFilter`) | 사람이 받아들임 (keep.md §8) |
| §8 images · documents API | s8_03 | ok | ok | 같음 | — |
| §8 sitemap | s8_04 | ok | ok | 같음 | — |
| §8 문서 다운로드 | s8_05 | ok | ok | 같음 | — |
| §8 외부 호출 (Maps, oEmbed) | s8_06 | ok | ok | 같음 (호출 주소 · 파라미터) | 실제 호출 응답은 확인 못 함 → 브라우저 개발자 도구의 네트워크 탭에서 `maps.googleapis.com` 요청을 본다 |
| §9 페이지 31개 트리 | s9_01 | ok | ok | 같음 (테스트 DB) | 실제 DB는 「4. 데이터」 |
| §9 이미지 37 · 원본 파일 · 컬렉션 4 | s9_02 | ok | ok | 같음 (원본 파일 sha256 포함) | 위와 같다 |
| §9 연결 데이터 | s9_03 | ok | ok | 같음 | 위와 같다 |
| §9 StreamField 손실 없이 그려짐 | s9_04 | ok | ok | 같음 (테스트 DB) | 실제 DB의 옛 텍스트 칸을 새 Wagtail이 읽는지는 확인 못 함 → DB를 올린 뒤 같은 페이지를 열어 본다 |

**정리**
- 유저 화면이 다른 줄은 **2줄**(§5 꼬리표 줄의 "bread" 검색, §8 쿼리 파라미터 줄의 `?search=bread`)이고, 원인은 하나(원본 검색 버그가 없어짐)다.
- 나머지 52줄은 테스트로 본 범위에서 같다.
- 브라우저가 필요해 확인하지 못한 것: ☰ 동작 · 강조 색 · 아이콘 모양 · 그림 위치 · 지도 · 실제 임베드 · 화질 · 실제 메일 발송.

## 4. 데이터

| 항목 | 원본 | 지금 | 판정 | 근거 |
|---|---|---|---|---|
| 실제 DB `bakerydemodb` | Wagtail 2.16 스키마, 페이지 31 · 이미지 37 · 컬렉션 4 | **그대로** (해시 같음). 새 판 마이그레이션 **62개가 적용 안 됨** | **올리지 않음.** 지금 이 DB로는 새 서버(`.venv312`)를 띄울 수 없다(「추측」: 마이그레이션이 빠진 상태라 실행하면 오류가 날 것으로 본다) | C9 · C10 |
| 실제 DB의 검색어 기록 | 검색어 4개 · 일별 조회 4건 (chocolate · london · circus · bread) | 그대로 (옛 테이블) | 올릴 때 지워진다(gap D3, `wagtailsearch/0008`). 빼 두었다가 다시 넣는 순서는 제안만 했다 | C9 · 이전 보고 |
| 테스트 DB (fixture로 넣음) | 페이지 31 · 이미지 37 · 컬렉션 4 · 태그 13 · 작성자 4 · 국가 25 · 빵 종류 18 · 재료 5 · 영업시간 42 · 푸터 문구 1 · 문의 항목 5 | 같음 | 같음 | `tests/expected/test_s9_0{1,2,3}_*.json`의 원본 값, 지금 C4에서 s9_01~03 ok |
| fixture 내용 | 객체 252 | 객체 252 | 내용 같음. 스키마에 맞춘 필드만 다르다: `wagtailcore.page.locale` 31, `grouppagepermission` `permission_type` → `permission` 6, 모델 이름 `wagtailsearch.*` → `wagtailsearchpromotions.*` 6, `form_data` 문자열 → 객체(내용 같음) 1 | C11 |
| 옛 마이그레이션 8개 | — | 모듈 이름만 바뀜 | 동작(operations) 같음 | C12 |
| 새 마이그레이션 | — | `base/0007_alter_formfield_choices_and_more.py`, `blog/0004_alter_blogpagetag_tag.py` | 실제 DB에는 아직 적용 안 됨 | C12 · C10 |
| 원본 그림 파일 | — | sha256 같음 (테스트 DB 기준) | 같음 | s9_02 ok (C4) |

## 5. 커밋

| 항목 | 지금 | 판정 | 근거 |
|---|---|---|---|
| 마지막 커밋 | `483b42e 테스트 및 수정 코드 반영`, 파일 94개 (+15348 / −149). 테스트와 코드가 **한 커밋**에 들어 있다 | 사람이 커밋함 | C14 |
| 원격 | `origin/docs/upgrade-notes`에 푸시됨 | — | C14 (`origin/docs/upgrade-notes` 표시) |
| 작업 트리 | 깨끗함 (이 보고서 `notes/report.md`만 새 파일) | — | C14 `git status --short` |
| 태그 | `legacy-start`(e6ce35a) · `tdd-baseline`(535bdd6) · `harness-ready`(b6e5673). 제안했던 `tests-baseline` · `upgrade-code`는 **없다** | CONTRACT D5의 베이스라인 커밋이 정해지지 않음 | C14 |
| `legacy-start` | 여전히 `e6ce35a` | 그대로 | C14 |
| 커밋에 들어가지 않은 것 | `.venv312/` · `bakerydemodb` · `__pycache__` | 맞음 (`.gitignore`) | C14 |

## CONTRACT 완료 기준과 대조

| 기준 | 판정 | 근거 |
|---|---|---|
| D1 새 가상환경이 목표 판 | 채움 | C1 · C2 · C3 |
| D2 새 환경 점검 깨끗 | 채움. 이전 단계의 `check` → no issues, `makemigrations --check` → No changes. 이 보고에서는 다시 돌리지 않았다 | 이전 실행 출력 |
| D3 원본 환경에서 테스트 통과 | **채우지 못함** (2개 실패) | C5 |
| D4 새 환경에서 테스트 통과 | 채움 (N=54) | C4 |
| D5 테스트 · 기대값이 베이스라인 뒤로 그대로 | **판정 불가**: 베이스라인 커밋 · 태그가 정해지지 않았다. 기대값은 올리기 전 해시와 같다 | C7 · C14 |
| D6 원본 그대로 | 채움 (`.venv` 판 목록 같음, DB 해시 같음). DB를 올리면 기준을 백업 파일로 옮겨야 한다 | C2 · C9 |
| D7 고른 문제가 풀렸다 | 일부. PB-01~06 · PB-10은 테스트로 확인했다. PB-11은 실제 DB에서 확인 못 함. PB-08 · PB-09의 운영 부분은 손대지 않음 | 위 표들 |

## 사람이 판단할 것

1. **유저 화면이 다른 2줄을 받아들일까요?** "bread" 검색에서 Bagel이 빠진 것(화면 · API)입니다. 이 대화에서 받아들이셨지만 `notes/decisions.md`에는 적혀 있지 않습니다.
2. **D3를 어떻게 맞출까요?** 받아들인 차이 때문에 지금 테스트는 원본 환경에서 2개가 실패합니다.
   - (가) D3 문구를 「받아들인 차이 2건은 원본 환경에서 실패하는 것이 맞다」로 바꿉니다.
   - (나) `accepted`가 원본 환경에서는 적용되지 않도록 테스트를 바꿉니다(예: Wagtail 판을 보고 고르기).
3. **베이스라인 태그(D5)를 어느 커밋에 둘까요?** 지금은 `483b42e` 하나에 테스트와 코드가 함께 있습니다.
4. **실제 DB 올리기를 진행할까요?** 이전에 제안한 순서: 백업(저장소 밖) → 검색어 4개 · 조회 4건 빼 두기 → `migrate` → 다시 넣기 → `update_index` → 전후 개수 비교 → 테스트. 이것이 끝나야 브라우저로 볼 줄들(위 「확인하지 못한 부분」)을 실제 화면에서 볼 수 있습니다.
5. 운영용 패키지와 설정(PB-08, PB-09의 나머지)은 이번 범위에 넣지 않았습니다. 넣을지 정해 주세요.
