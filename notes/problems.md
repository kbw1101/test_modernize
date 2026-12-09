# 문제 기록 (초안) — bakerydemo → Wagtail 8.1 · Django 6 · Python 3.12

`notes/gap.md`의 차이 분석을 문제 단위로 묶은 **초안**이다. 어느 것을 올릴지는 따로 고른다.

- 참고: `notes/request.md`(요청), `notes/keep.md`(지켜야 할 기능, 아래 `keep §n`), `notes/gap.md`(차이 분석, 아래 `gap P1`처럼 행 ID로 표시)
- **올린 기준:** gap.md에서 영향이 **막음**인 행, 그리고 keep.md 기능을 깨뜨릴 위험이 **높음·중간**인 행.
- **뺀 기준:** 위험이 **낮음·없음**인 행, 그리고 keep 범위 밖이면서 막지도 않는 행. 이 행들은 맨 아래 「올리지 않은 줄」에 이유와 함께 모았다.
- **「추측」:** gap.md에서 추측으로 표시한 근거는 여기서도 그대로 「추측」이라고 적었다.
- 아래 명령은 모두 `bakerydemo` 폴더의 PowerShell 기준이다. `python`은 `.venv\Scripts\python.exe`를 뜻한다.

## 공통 준비 — 기준 스냅샷

여러 문제의 확인 방법이 "업그레이드 전과 비교"다. 그래서 **아무것도 고치기 전에**, 지금 판(2.16)에서 기준 스냅샷을 한 번 떠 둔다.

```powershell
python manage.py runserver 127.0.0.1:8000        # 다른 창에서 실행해 둔다
mkdir snapshot\before -Force
curl.exe -s "http://127.0.0.1:8000/api/v2/pages/?limit=50" -o snapshot\before\api_pages.json
# 각 페이지 상세: /api/v2/pages/<id>/  (id는 api_pages.json의 items[].id)
# 화면: / /blog/ /blog/tags/<slug>/ /breads/ /breads/?page=2 /locations/ /locations/<slug>/ /search/?q=bread /gallery/ /about/ /contact-us/ /sitemap.xml
```

`snapshot\`은 저장소에 넣지 않는다. 넣지 않을 거면 `.gitignore`에 추가할지 정해야 한다.

## 목록

| ID | 제목 | 분류 | gap 행 | keep 영향 | 함께 풀 문제 |
|---|---|---|---|---|---|
| PB-01 | Python · Django · Wagtail 판 상한과 하위 패키지 | 막음 | P1, P2, P3, P4 | 전체 | PB-02, PB-03, PB-04, PB-05 |
| PB-02 | 없어진 Wagtail 모듈 import (`wagtail.core`, 편집 패널) | 막음 | C1, C2, C3 | 전체 | PB-01, PB-10, PB-11 |
| PB-03 | wagtailfontawesome — 기동 실패와 아이콘 | 막음 | P6, T1 | §0 | PB-01 |
| PB-04 | django-debug-toolbar 3.x | 막음 | P5 | — (`/__debug__/`) | PB-01 |
| PB-05 | modeladmin 제거 | 막음 | C4 | — (관리자 화면) | PB-01, PB-02 |
| PB-06 | 검색어 기록 `Query` 이동 | 막음 | C5 | §5 | PB-07, PB-10 |
| PB-07 | 검색 결과가 달라질 수 있음 | 높음 | C8 | §5 | PB-01, PB-06 |
| PB-08 | 운영용 패키지가 오래됨 | 막음 (운영) | P8, P9 | §5 운영, §9 | PB-09 |
| PB-09 | Django에서 없어진 설정 | 중간 | C9 | §2, §4, §9 | PB-08 |
| PB-10 | 초기 데이터 fixture가 옛 스키마 | 막음 | D1, D2, D3, D5 | §9 | PB-02, PB-06, PB-11 |
| PB-11 | StreamField 저장 형식 전환 | 높음 | D4 | §9, 본문이 있는 모든 화면 | PB-02, PB-10 |
| PB-12 | 블로그 태그 목록과 순서 | 중간 | C11 | §2 | PB-01 |
| PB-13 | 문의 폼 제출과 메일 | 중간 | C12 | §6 | — |
| PB-14 | 이미지 렌디션 화질 변화 | 중간 | F2 | §1, §2, §3, §4, §7, §9 | — |
| PB-15 | 외부 연동 API v2 응답과 v2 폐지 일정 | 높음 | A1 | §8 | PB-01 |

### 함께 풀어야 하는 묶음

- **기동 묶음 (PB-01 · PB-02 · PB-03 · PB-04 · PB-05):** 새 import 경로(`wagtail.models` 등)는 Wagtail 3.0부터만 있다. 그래서 PB-02 코드 수정은 PB-01의 Wagtail 업그레이드와 **같은 단계**에서 해야 한다. PB-03·PB-04·PB-05까지 풀려야 `manage.py check`가 통과한다. 하나만 풀어서는 확인할 수 없다.
- **데이터 묶음 (PB-02 · PB-10 · PB-11):** 마이그레이션 파일(C2)이 import돼야 `migrate`가 돌고, `migrate`가 돌아야 StreamField 전환(PB-11)과 fixture 적재(PB-10)를 확인할 수 있다. fixture 본문이 JSON **문자열**이라는 점(D4)은 PB-10과 PB-11 양쪽에 걸린다.
- **검색 묶음 (PB-06 · PB-07 · PB-10):** 검색어 기록 모델이 옮겨지면 fixture의 `wagtailsearch.query` 행(D3)도 함께 바꿔야 한다. 검색 결과 비교(PB-07)는 PB-06이 풀려 `/search/`가 열려야 할 수 있다.
- **운영 묶음 (PB-08 · PB-09):** whitenoise와 django-storages를 올리는 것과 storage 설정을 바꾸는 것은 한 번에 해야 한다.
- **패키지 연쇄 (PB-01 → PB-07 · PB-12 · PB-15):** Wagtail 8.1을 올리면 modelsearch(검색), django-taggit 5 이상(태그), DRF 3.18 이상(API)이 함께 올라온다. 이 세 문제는 PB-01 뒤에야 확인할 수 있다.

---

## PB-01 Python · Django · Wagtail 판 상한과 하위 패키지

- **분류:** 막음 · **keep 영향:** 전체 · **함께:** PB-02, PB-03, PB-04, PB-05
- **근거:**
  - `Dockerfile:1`, `Dockerfile:33`은 python 3.9, `runtime.txt:1`은 3.10.2, `.venv`는 3.10.22다. Django 6.0은 `requires_python >=3.12`, Wagtail 8.1.1은 `>=3.11`이다. (gap P1)
  - `requirements/base.txt:1`은 `Django>=4.0,<4.1`이다. Wagtail 8.1.1은 `Django>=5.2`를 요구한다. (gap P2)
  - `requirements/base.txt:3`은 `wagtail>=2.16,<2.17`이다. (gap P3)
  - Wagtail 8.1.1이 요구하는 하위 패키지: `django-modelcluster>=6.5,<7`, `django-taggit>=5.0,<7`, `django-treebeard>=4.8,<6`, `djangorestframework>=3.18,<4`, `Willow>=1.11,<2` 등. 지금 설치판은 5.3, 2.1.0, 4.7.1, 3.15.1, 1.4.1이다. (gap P4)
  - Wagtail 문서는 기능 릴리스를 하나씩 올리고, Django·Python 업그레이드는 별도 단계로 하라고 권한다. Python 3.12는 Wagtail 5.2부터, Django 6.0은 7.2부터 지원된다.
- **완료 상태:**
  - `.venv`의 Python이 3.12.x다.
  - Django 6.0.x와 Wagtail 8.1.x가 설치돼 있고, `pip check`가 통과한다.
  - `requirements/*.txt`, `Dockerfile`, `runtime.txt`가 같은 판을 가리킨다.
- **확인 방법:**
  ```powershell
  .venv\Scripts\python.exe --version                       # Python 3.12.x
  py -3.15 ..\setup\kituv.py pip list -p .venv              # django 6.0.x, wagtail 8.1.x
  py -3.15 ..\setup\kituv.py pip check -p .venv             # All installed packages are compatible
  Select-String -Path Dockerfile,runtime.txt,requirements\*.txt -Pattern 'python|Django|wagtail'
  ```

## PB-02 없어진 Wagtail 모듈 import (`wagtail.core`, 편집 패널)

- **분류:** 막음 · **keep 영향:** 전체 · **함께:** PB-01(같은 단계), PB-10, PB-11
- **근거:**
  - `wagtail.core`는 3.0에서 `wagtail`로 이름이 바뀌었고 5.0에서 제거됐다. 쓰는 곳: `settings/base.py:60`, `urls.py:9`, `base/blocks.py:3`, `base/models.py:16-17`, `blog/models.py:14-15`, `breads/models.py:10-11`, `locations/models.py:9`, `:11`, `base/templatetags/navigation_tags.py:3`, `search/views.py:5`, `base/management/commands/load_initial_data.py:8`. (gap C1)
  - 마이그레이션 파일 8개도 같은 모듈을 import한다: `base/migrations/0001_initial.py:8-9`, `0002_auto_20170329_0055.py:6-7`, `blog/migrations/0001_initial.py:10-11`, `0003_…:6-7`, `breads/migrations/0001_initial.py:8-9`, `0003_…:6-7`, `locations/migrations/0001_initial.py:9-10`, `0003_…:6-7`. (gap C2)
  - `edit_handlers`, `StreamFieldPanel`, `ImageChooserPanel`, `SnippetChooserPanel`은 3.0에서 `FieldPanel`로 대체됐고 5.0에서 제거됐다. 쓰는 곳: `base/models.py:8-15`, `:19`, `blog/models.py:13`, `:16`, `:18`, `breads/models.py:7-8`, `:14`, `locations/models.py:10`, `:13`. (gap C3)
- **완료 상태:**
  - 프로젝트 코드와 마이그레이션 파일에 옛 모듈 이름이 남아 있지 않다.
  - `manage.py check`가 통과한다.
  - 빈 DB에서 `migrate`가 끝까지 돈다.
- **확인 방법:**
  ```powershell
  Select-String -Path bakerydemo\*.py,bakerydemo\*\*.py,bakerydemo\*\*\*.py,bakerydemo\*\*\*\*.py -Pattern 'wagtail\.core|edit_handlers|StreamFieldPanel|ImageChooserPanel|SnippetChooserPanel'   # 0건
  python manage.py check
  Move-Item bakerydemodb bakerydemodb.bak              # 기존 DB를 옆으로 옮겨 둔다 (settings/base.py:119 의 DB 파일)
  python manage.py migrate                             # 빈 DB에서 끝까지 도는지
  # 시험이 끝나면: Remove-Item bakerydemodb; Move-Item bakerydemodb.bak bakerydemodb
  ```
  - 이미 적용된 마이그레이션 파일을 고치는 일이다. 기존 DB(`bakerydemodb`)에서 `python manage.py showmigrations`의 적용 상태가 그대로인지도 본다.

## PB-03 wagtailfontawesome — 기동 실패와 아이콘

- **분류:** 막음 · **keep 영향:** §0 (푸터 아이콘, 경로 표시의 홈 아이콘) · **함께:** PB-01
- **근거:**
  - `requirements/base.txt:4`, `settings/base.py:65`. 설치된 코드 `.venv/…/wagtailfontawesome/wagtail_hooks.py:11`과 `:13`이 `wagtail.core`·`wagtail.wagtailcore`를 import하는데, 둘 다 Wagtail 5.0 이상에는 없다. 같은 파일 `:2`의 `pkg_resources`는 지금도 제거 예정 경고를 낸다. 최신 1.2.1(2020)도 같은 import를 쓰는지는 「추측」이다. (gap P6)
  - `templates/includes/head.html:30-31`이 `{% load wagtailfontawesome %}`와 `{% fontawesome_css %}`를 쓰고, 아이콘은 `templates/includes/footer.html:9-27`과 `templates/tags/breadcrumbs.html:11`에서 쓴다. 패키지를 빼면 모든 페이지가 템플릿 에러가 난다. (gap T1)
- **완료 상태:**
  - Wagtail 8.1에서 `manage.py check`가 통과한다.
  - 모든 화면이 200으로 응답한다.
  - 푸터의 GitHub·Twitter·링크 아이콘과 경로 표시의 홈 아이콘이 지금처럼 보인다.
- **확인 방법:**
  ```powershell
  python manage.py check
  foreach ($u in '/','/blog/','/breads/','/locations/','/gallery/','/about/','/contact-us/','/search/?q=bread') { "$u " + (curl.exe -s -o NUL -w "%{http_code}" "http://127.0.0.1:8000$u") }
  ```
  - 브라우저로 `/blog/wild-yeast/`를 열어 푸터 아이콘 3개와 경로 표시의 홈 아이콘이 보이는지 기준 스냅샷과 눈으로 비교한다.
  - 개발자 도구 Network 탭에서 아이콘 CSS와 폰트 요청이 404가 아닌지 본다.

## PB-04 django-debug-toolbar 3.x

- **분류:** 막음 · **keep 영향:** keep 기능은 아님(`/__debug__/` 경로) · **함께:** PB-01
- **근거:** `requirements/base.txt:5`가 `<4`로 묶여 있다(설치 3.8.1). 쓰는 곳: `settings/base.py:66`, `:78`, `urls.py:5`, `:24`. Django 6.0 지원은 debug-toolbar 6.2.0부터다(최신 9.0.0). 또 `urls.py:24`는 DEBUG 조건 없이 항상 등록된다. (gap P5)
- **완료 상태:**
  - Django 6에서 지원되는 판이 설치돼 있거나, 아예 빠져 있다.
  - `manage.py check`가 통과한다.
  - 운영 설정(`DJANGO_SETTINGS_MODULE=bakerydemo.settings.production`)에서는 `/__debug__/`가 노출되지 않는다. 노출 여부는 정할 사항이다.
- **확인 방법:**
  ```powershell
  py -3.15 ..\setup\kituv.py pip list -p .venv | Select-String debug-toolbar
  python manage.py check
  $env:DJANGO_SETTINGS_MODULE="bakerydemo.settings.production"; python manage.py check --deploy
  ```

## PB-05 modeladmin 제거

- **분류:** 막음 · **keep 영향:** 없음(관리자 화면). 그래도 기동을 막으므로 올린다. · **함께:** PB-01, PB-02
- **근거:**
  - `settings/base.py:57`, `base/wagtail_hooks.py:1-2`, `:71-72`. modeladmin은 Wagtail 5.1에서 deprecated, 6.0에서 제거돼 외부 패키지 wagtail-modeladmin으로 분리됐다. (gap C4)
  - 대체 수단인 SnippetViewSet으로 옮기면 이미 `@register_snippet`으로 등록된 모델과 겹친다: `base/models.py:26`, `:85`, `breads/models.py:19`, `:40`, `:62`. 실제로 충돌하는지는 「추측」이다.
- **완료 상태:**
  - `manage.py check`가 통과한다.
  - 관리자 메뉴에서 Bread Categories(Ingredients·Types·Countries)와 Bakery Misc(People·Footer Text)를 지금처럼 열고 편집할 수 있다.
- **확인 방법:**
  - `python manage.py check`를 실행한다.
  - `/admin/`에 로그인해 위 다섯 목록을 각각 열고, 한 건씩 편집 화면에 들어가 본다.

## PB-06 검색어 기록 `Query` 이동

- **분류:** 막음 · **keep 영향:** §5 검색(검색어 기록, 화면 자체) · **함께:** PB-07, PB-10
- **근거:**
  - `search/views.py:6`이 `from wagtail.search.models import Query`이고, `:38-41`에서 검색어를 기록한다.
  - `urls.py:11`이 검색 뷰를 import하므로, 이 import가 실패하면 사이트 전체가 기동하지 못한다.
  - `Query`는 Wagtail 5.0에서 `wagtail.contrib.search_promotions`로 옮겨졌다(이 앱은 이미 `settings/base.py:44`에 있음). 6.0에서 옛 경로가 완전히 없어졌다는 문장은 노트에 없어 「추측」이다. (gap C5)
- **완료 상태:**
  - `/search/?q=bread`가 200으로 응답한다.
  - 같은 검색을 한 번 하면 그 검색어의 기록이 하나 늘어난다.
- **확인 방법:**
  ```powershell
  curl.exe -s -o NUL -w "%{http_code}" "http://127.0.0.1:8000/search/?q=bread"     # 200
  python manage.py shell -c "from wagtail.contrib.search_promotions.models import Query; q=Query.get('bread'); print(sum(h.hits for h in q.daily_hits.all()))"
  ```
  - 검색을 한 번 더 한 뒤 shell 명령을 다시 실행해 숫자가 1 늘었는지 본다. `daily_hits`라는 이름이 맞는지는 「추측」이다. 안 맞으면 관리자 화면 검색어 보고서에서 본다.

## PB-07 검색 결과가 달라질 수 있음

- **분류:** 높음 · **keep 영향:** §5 (검색 대상 세 종류, 결과 라벨, 결과 없음 문구, 10개씩 페이지) · **함께:** PB-01, PB-06
- **근거:**
  - 검색 설정은 `settings/base.py:179-184`(database 백엔드), 로직은 `search/views.py:17-34`, 인덱스 생성은 `load_initial_data.py:42`(`update_index`)에 있다.
  - Wagtail 7.2부터 검색이 외부 라이브러리 `modelsearch`로 처리되고, 7.4에서는 SQLite 랭킹이 추가됐다.
  - 결과 집합이나 순서가 실제로 달라지는지는 「추측」이다. (gap C8)
- **완료 상태:**
  - 정해 둔 검색어 목록(예: `bread`, `rye`, `yeast`, `Reykjavik`, `soda`, 결과가 없을 말, 빈 검색어)마다 결과 페이지 제목들과 "Blog post: / Location: / Bread" 라벨이 기준 스냅샷과 같다.
  - 순서가 달라져도 되는지는 정해야 한다.
- **확인 방법:**
  ```powershell
  python manage.py update_index
  foreach ($q in 'bread','rye','yeast','Reykjavik','soda','zzzz','') { curl.exe -s "http://127.0.0.1:8000/search/?q=$q" -o "snapshot\after\search_$q.html" }
  fc.exe snapshot\before\search_bread.html snapshot\after\search_bread.html
  ```

## PB-08 운영용 패키지가 오래됨

- **분류:** 막음 (운영 이미지) · **keep 영향:** §5 검색(운영에서 Elasticsearch를 쓸 때), §9 운영 환경의 이미지·정적 파일 · **함께:** PB-09
- **근거:**
  - Elasticsearch: `requirements/production.txt:2`가 `elasticsearch==5.5.3`이고, `settings/production.py:51`, `:54`가 `elasticsearch5` 백엔드와 `RequestsHttpConnection`을 쓴다. ES 5·6 백엔드는 Wagtail 6.0에서 제거됐고, 지금 지원은 ES 7·8·9와 OpenSearch 2·3이다. 환경변수 `ELASTICSEARCH_ENDPOINT`를 설정했을 때만 실패한다. (gap P8)
  - 나머지 운영 패키지: `requirements/production.txt:7` whitenoise `<5.1`(최신 6.12.0, Django 4.2–6.0), `:8` boto3 1.9.189, `:9` google-cloud-storage 1.20, `:10` django-storages `<1.9`(최신 1.14.6), `:12` botocore `<1.13`. 이 판들이 Python 3.12·Django 6에서 실패하는지는 「추측」이다. (gap P9)
- **완료 상태:**
  - `docker compose up --build`로 앱이 뜬다. 로그에 `Running migrations`와 `spawned uWSGI`가 나온다.
  - `/`이 200으로 응답하고 이미지와 CSS가 깨지지 않는다.
  - Elasticsearch를 계속 지원할지, 지원한다면 어느 판인지 정해져 있다.
- **확인 방법:**
  ```powershell
  docker compose up --build -d
  docker compose logs app | Select-String 'Running migrations|spawned uWSGI'
  curl.exe -s -o NUL -w "%{http_code}" http://localhost:8000/
  ```

## PB-09 Django에서 없어진 설정

- **분류:** 중간 · **keep 영향:** §9 운영 이미지(S3·GCS 저장, whitenoise), §2·§4 날짜와 시간 표기 · **함께:** PB-08
- **근거:**
  - `settings/base.py:152`의 `USE_L10N`은 Django 5.0에서 제거됐다.
  - `settings/production.py:92`의 `STATICFILES_STORAGE`와 `:101`, `:110`의 `DEFAULT_FILE_STORAGE`는 Django 5.1에서 제거됐다.
  - 이 설정을 남겨 두면 에러 없이 무시되는지는 「추측」이다. 무시된다면 운영에서 S3·GCS 대신 로컬에 저장되고, whitenoise 매니페스트도 적용되지 않는다. (gap C9)
- **완료 상태:**
  - 운영 설정에서 정적 파일이 해시가 붙은 이름(매니페스트)으로 나간다.
  - `AWS_STORAGE_BUCKET_NAME`이나 `GS_BUCKET_NAME`을 주면 업로드가 그 저장소로 간다.
  - 블로그 날짜와 매장 영업시간 표기가 기준 스냅샷과 같다.
- **확인 방법:**
  ```powershell
  $env:DJANGO_SETTINGS_MODULE="bakerydemo.settings.production"; python manage.py diffsettings | Select-String 'STORAGE|USE_L10N'
  python manage.py collectstatic --noinput; Get-ChildItem bakerydemo\collect_static\css\main.*.css   # 해시 붙은 파일이 있는지
  ```
  - `/blog/`과 `/locations/reykjavik/`의 HTML에서 날짜·시간 부분을 기준 스냅샷과 비교한다.

## PB-10 초기 데이터 fixture가 옛 스키마

- **분류:** 막음 (새 환경 구성) · **keep 영향:** §9 데이터 (페이지 31개, 이미지 37개 등) · **함께:** PB-02, PB-06, PB-11
- **근거:**
  - `base/fixtures/bakerydemo.json:1517~`: 페이지 31개에 `locale`·`translation_key` 필드가 하나도 없다. Wagtail 7.3에서 fixture의 `locale_id`를 자동으로 채워 주던 동작이 제거됐다. (gap D1)
  - `bakerydemo.json:1458`의 `permission_type`: Wagtail 5.1에서 `permission` 외래키로 바뀌었고 6.0에서 필드가 제거됐다. (gap D2)
  - `bakerydemo.json:1142`, `:1149`, `:1156`의 `wagtailsearch.query`와 `querydailyhits`: 검색어 모델이 옮겨졌다(PB-06). 이 행들 때문에 실패하는지는 「추측」이다. (gap D3)
  - 이 fixture를 쓰는 곳: `.travis.yml:25`, `app.json:12`, `docker-entrypoint.sh:16`. (gap D5)
- **완료 상태:**
  - 빈 DB에서 `migrate` 후 `load_initial_data`가 에러 없이 끝난다.
  - 적재 결과의 개수가 지금과 같다: 페이지 31, 이미지 37, 컬렉션 4, 태그 13, 작성자 4, 국가 25, 빵 종류 18, 재료 5, 영업시간 42, 문의 항목 5, 그룹 2와 그 페이지 권한.
- **확인 방법:**
  ```powershell
  python manage.py migrate; python manage.py load_initial_data
  python manage.py shell -c "from wagtail.models import Page; from wagtail.images.models import Image; from taggit.models import Tag; print(Page.objects.count(), Image.objects.count(), Tag.objects.count())"
  # 기대값: 31 37 13. 다른 개수도 같은 방식으로 센다.
  ```
  - 빈 DB에서 시험하려면 기존 `bakerydemodb`를 먼저 백업하고 옮겨 둔다.

## PB-11 StreamField 저장 형식 전환

- **분류:** 높음 · **keep 영향:** §9 데이터, 그리고 본문이 있는 모든 화면(홈, 블로그 글, 빵, 매장, 소개, 문의) · **함께:** PB-02, PB-10
- **근거:**
  - StreamField 필드: `base/models.py:124`, `:174`, `:306`, `:350`, `blog/models.py:70`, `breads/models.py:101`, `locations/models.py:142`.
  - `use_json_field`는 Wagtail 3.0에서 도입됐고 5.0에서 필수가 됐다(5.0 이전 마이그레이션은 예외). 6.0부터는 효과가 없다.
  - JSON 칼럼으로 바꾸는 마이그레이션이 필요하고, 그 전까지 `.travis.yml:24`의 `makemigrations --check`가 실패한다.
  - fixture의 본문은 JSON을 **문자열**로 담고 있다. 전환 중 손실이 생기는지, 이 문자열이 새 형식에서 제대로 읽히는지는 「추측」이다. (gap D4)
- **완료 상태:**
  - `makemigrations --check`가 "No changes detected"를 낸다.
  - 기존 DB와 fixture로 새로 만든 DB 양쪽에서, 페이지마다 본문 블록의 종류와 개수가 기준과 같다.
  - 본문이 있는 화면의 HTML이 기준 스냅샷과 같다.
- **확인 방법:**
  ```powershell
  python manage.py makemigrations --check --dry-run
  python manage.py shell -c "from wagtail.models import Page; [print(p.id, p.title, [b.block_type for b in p.specific.body]) for p in Page.objects.live() if hasattr(p.specific,'body')]" > snapshot\after\blocks.txt
  fc.exe snapshot\before\blocks.txt snapshot\after\blocks.txt
  ```
  - 위 shell 명령은 업그레이드 **전에도** 같은 방법으로 떠서 `snapshot\before\blocks.txt`로 저장해 둔다(`wagtail.models` 대신 `wagtail.core.models` 사용).

## PB-12 블로그 태그 목록과 순서

- **분류:** 중간 · **keep 영향:** §2 (글 목록 순서, 태그를 누르면 그 태그의 글만 남음) · **함께:** PB-01(taggit 5 이상)
- **근거:**
  - 태그 화면의 글 목록 `blog/models.py:206-210`에는 `order_by`가 없다. 지금은 페이지 트리 순서로 나온다.
  - 태그 목록은 `:213-219`에서 `sorted(set(tags))`로 만든다. 이 정렬은 taggit의 Tag 비교 동작에 기대고 있다.
  - taggit이 2.1.0에서 5.0 이상으로 올라간다. 정렬과 순서가 바뀌는지는 「추측」이다. route 데코레이터(`:181-198`)는 제거 계획이 없다. (gap C11)
- **완료 상태:**
  - `/blog/`의 글 순서(작성일 최신순)와 태그 목록이 기준 스냅샷과 같다.
  - `/blog/tags/<slug>/`마다 남는 글과 순서가 기준과 같다. 태그 화면 순서를 유지할지 바꿀지 먼저 정해 둔다.
  - `/blog/tags/없는태그/`는 `/blog/`로 리다이렉트되고 안내 메시지가 나온다.
- **확인 방법:**
  ```powershell
  python manage.py shell -c "from taggit.models import Tag; print([t.slug for t in Tag.objects.all()])"
  # 각 slug로: curl.exe -s http://127.0.0.1:8000/blog/tags/<slug>/ -o snapshot\after\tag_<slug>.html  → fc.exe 로 before와 비교
  curl.exe -s -o NUL -w "%{http_code} %{redirect_url}" http://127.0.0.1:8000/blog/tags/no-such-tag/   # 302 → /blog/
  ```

## PB-13 문의 폼 제출과 메일

- **분류:** 중간 · **keep 영향:** §6 (문의를 보내면 감사 화면, 제출 기록 저장, 메일 발송) · **함께:** —
- **근거:**
  - 문의 페이지 모델은 `base/models.py:330-367`, 메일 백엔드 설정은 `settings/production.py:31`(console)에 있다.
  - Wagtail 8.0에서 폼 빌더의 관리자 쪽이 바뀌었다. Django 6.0에서는 메일 API가 현대화됐고 위치 인자 사용이 deprecated됐다.
  - 사용자 화면에 미치는 영향은 「추측」이다. (gap C12)
  - 참고: fixture의 문의 항목 종류는 singleline·email·dropdown·multiline뿐이다(`bakerydemo.json:56-116`). 그래서 Django 6의 URLField 기본 https 변경은 해당하지 않는다.
- **완료 상태:**
  - `/contact-us/`에 필수 항목을 채워 보내면 감사 화면(thank_you_text)이 뜬다.
  - 제출 기록이 1건 늘어난다.
  - 서버 콘솔에 메일 내용(수신 주소, 제목)이 출력된다.
  - 필수 항목을 비우고 보내면 오류가 표시된다.
- **확인 방법:**
  - 브라우저로 `/contact-us/`에서 한 번 제출하고, `runserver` 창의 콘솔 메일 출력을 본다.
  ```powershell
  python manage.py shell -c "from wagtail.contrib.forms.models import FormSubmission; print(FormSubmission.objects.count())"   # 제출 전후 +1
  ```

## PB-14 이미지 렌디션 화질 변화

- **분류:** 중간 · **keep 영향:** §1 홈, §2 블로그, §3 빵, §4 매장, §7 갤러리, §9 이미지 · **함께:** —
- **근거:**
  - 모든 `{% image %}` 태그가 영향을 받는다. 예: `templates/base/home_page.html`(`fill-1920x600`), `templates/blog/blog_index_page.html`(`fill-850x450-c50`).
  - Wagtail 7.3에서 JPEG 기본 화질이 85에서 76으로 낮아졌다. 8.0부터는 AVIF·WebP를 PNG로 바꾸지 않는다(fixture 원본은 jpg·png).
  - 화면에서 차이가 보이는지는 「추측」이다. (gap F2)
- **완료 상태:**
  - 원본 이미지 37개는 그대로다(파일과 해시 동일).
  - 렌디션 화질을 기존처럼 85로 유지할지, 새 기본값을 받아들일지 정해져 있고, 그 결정대로 렌디션이 만들어진다.
- **확인 방법:**
  ```powershell
  Get-FileHash bakerydemo\media\original_images\* | Export-Csv snapshot\after\originals.csv   # before와 비교
  python manage.py shell -c "from wagtail.images.models import Rendition; Rendition.objects.all().delete()"   # 렌디션 다시 만들기 (원본은 지워지지 않음)
  ```
  - 홈과 블로그 목록을 열어 `bakerydemo\media\images\`에 새로 생긴 렌디션 파일의 크기를 기준과 비교하고, 화질을 눈으로 비교한다.
  - 화질 85를 유지하는 설정 이름(`WAGTAILIMAGES_JPEG_QUALITY`)은 이번에 문서로 다시 확인하지 않았다(「추측」).

## PB-15 외부 연동 API v2 응답과 v2 폐지 일정

- **분류:** 높음 · **keep 영향:** §8 (`/api/v2/pages/` 응답의 항목 이름과 값, images·documents 엔드포인트) · **함께:** PB-01(DRF 3.18 이상)
- **근거:**
  - 엔드포인트 등록은 `api.py:14-16`에 있고, 모델에는 `api_fields`가 없다.
  - Wagtail 8.1에서 v2 deprecation이 예고됐다: 8.2부터 경고, 9.0에서 제거(8.0에서 v3 미리보기).
  - 8.0에서 rich text의 HTML 직렬화가 추가됐고, DRF가 3.15.1에서 3.18 이상으로 올라간다.
  - meta 필드 변경은 노트에서 찾지 못했다. 응답이 실제로 달라지는지는 「추측」이다. (gap A1)
- **완료 상태:**
  - `/api/v2/pages/`(목록), `/api/v2/pages/<id>/`(31개 전부), `/api/v2/images/`, `/api/v2/documents/` 응답의 키와 값이 기준 스냅샷과 같다. 다른 부분이 있으면 그 이유가 적혀 있다.
  - v2를 언제까지 유지하고 v3로 언제 옮길지 계획이 정해져 있다.
- **확인 방법:**
  ```powershell
  curl.exe -s "http://127.0.0.1:8000/api/v2/pages/?limit=50" -o snapshot\after\api_pages.json
  python -c "import json,sys; a=json.load(open(sys.argv[1],encoding='utf-8')); b=json.load(open(sys.argv[2],encoding='utf-8')); print('SAME' if a==b else 'DIFF')" snapshot\before\api_pages.json snapshot\after\api_pages.json
  # 상세 31개와 images·documents도 같은 방식으로 비교한다
  ```

---

## 올리지 않은 줄

| gap 행 | 항목 | 올리지 않은 이유 |
|---|---|---|
| P7 | django-dotenv 1.4.1 | 설치된 코드가 `os`·`re`·`sys`·`warnings`만 써서 3.12에서도 동작할 것으로 보이며, keep 기능에 영향이 없다(위험 낮음). |
| C6 | `BASE_URL` → `WAGTAILADMIN_BASE_URL` | 관리자 알림 메일의 링크에만 쓰여 keep 범위 밖이고, 기동을 막지도 않는다. |
| C7 | 검색 설정 `INDEX` | 제거는 Elasticsearch·OpenSearch 쪽 설명이라 database 백엔드에는 영향이 낮다고 본다(「추측」). PB-07을 확인할 때 같이 보면 된다. |
| C10 | `DEFAULT_AUTO_FIELD` | `AutoField`로 명시돼 있어 Django 6의 기본값 변경과 무관하다(안전). |
| C13 | 매장 영업 상태 판정 | 업그레이드로 바뀌는 항목이 없다. 경고 정리 중 `timezone.now()`로 바꾸지만 않으면 그대로다(위험 낮음). |
| T2 | userbar | 커스텀 hook이 없어 해당하지 않고, 로그인한 편집자에게만 보여 keep 범위 밖이다. |
| T3 | 블로그 태그 화면 렌더링 (`page` 없이 render) | 업그레이드로 바뀌는 항목이 없는 현재 동작이다. 태그 목록과 순서는 PB-12에서 다룬다. |
| T4 | 임베드 블록 oEmbed 공급자 | 제거된 공급자가 현재 데이터와 관계없을 것으로 본다(YouTube는 해당 없음, 위험 낮음). |
| F1 | ☰ 메뉴·드롭다운 | jQuery와 Bootstrap 3를 `static/`에 동봉하고 있어 백엔드 업그레이드와 무관하다. |
| F3 | Google 지도 | 업그레이드와 무관한 외부 스크립트다. |
| F4 | sitemap | 지금 200으로 응답하고, 번역 페이지가 없어 출력이 바뀔 가능성이 낮다(「추측」). |
| D6 | 페이지 트리·URL (draft 검증, 자동 리다이렉트) | 바뀌는 것은 관리자 쪽 동작이고, 사용자 화면에 미치는 영향은 낮다. |
