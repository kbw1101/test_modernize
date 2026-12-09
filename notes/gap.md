# 업그레이드 갭 — bakerydemo → Wagtail 8.1 · Django 6 · Python 3.12

요청은 `notes/request.md`, 지켜야 할 기능은 `notes/keep.md`에 있다. 이 문서는 그 기능을 지키면서 목표 판으로 올릴 때 **무엇이 막히고 무엇이 깨질 수 있는지**를 정리한다. 아직 코드는 아무것도 고치지 않았다.

## 현재와 목표

| | 현재 (설치된 판) | 목표 |
|---|---|---|
| Python | 3.10.22 (`.venv`) · Dockerfile 3.9 · runtime.txt 3.10.2 | 3.12 |
| Django | 4.0.10 | 6.0.x |
| Wagtail | 2.16.3 | 8.1.x (최신 패치 8.1.1, 2026-12-07) |

- 설치된 판은 `py -3.15 ..\setup\kituv.py pip list -p .venv`로 확인했다. 이 PC에는 `py -3.12`가 없어서 3.15로 실행했다. 이 스크립트는 3.12 이상이면 동작한다. `pip check` 결과는 "All installed packages are compatible"였다.
- Wagtail 지원 표(Upgrading Wagtail 문서) 기준:
  - 2.16은 Django 3.2–4.0, Python 3.7–3.10만 지원한다.
  - Python 3.12는 **Wagtail 5.2**부터 지원한다.
  - Django 6.0은 **Wagtail 7.2**부터 지원한다.
  - 8.1은 Django 5.2·6.0·6.1, Python 3.11–3.15를 지원한다.
  - Django 6.0 자체는 Python 3.12 이상만 지원한다.
- Wagtail 문서는 "**기능 릴리스를 한 번에 하나씩**" 올리라고 권한다. Django와 Python 업그레이드도 Wagtail 업그레이드와 **별도 단계로** 하라고 권한다.

## 표기

- **확인(코드)**: 이 저장소나 `.venv`에 설치된 코드를 직접 읽었거나 실행해서 확인했다.
- **확인(문서)**: Wagtail·Django 공식 릴리스 노트나 PyPI 메타데이터에 적혀 있다. 출처는 맨 아래에 있다.
- **추측**: 위 두 가지로 직접 확인하지 못했다. 목표 판을 실제로 설치해 보지 않았으므로 "실제로 깨지는지"는 모두 이 등급이거나, 문서에 근거한 예상이다.
- **막음**: 설치, 기동, 마이그레이션, 초기 데이터 적재 중 하나를 실패시킨다.
- **높음 / 중간 / 낮음 / 없음**: keep.md 기능이 깨질 위험의 크기다.
- `keep §n`은 keep.md의 절 번호다.

## 갭 표

| # | 구분 | 항목 | 근거 — 이 저장소 (파일:줄) | 근거 — 요구 범위·문서 | 영향 | keep.md 기능 | 확인 |
|---|---|---|---|---|---|---|---|
| P1 | 패키지 | Python 판 고정 | `Dockerfile:1`, `Dockerfile:33` (python 3.9) · `runtime.txt:1` (3.10.2) · `.venv` 3.10.22 | Django 6.0.11 `requires_python >=3.12` · Wagtail 8.1.1 `>=3.11` | **막음** | 전체 | 확인(코드·문서) |
| P2 | 패키지 | Django 상한 | `requirements/base.txt:1` `Django>=4.0,<4.1` (설치 4.0.10) | Wagtail 8.1.1 `Django>=5.2` · 2.16.3 `Django<4.1,>=3.2` | **막음** | 전체 | 확인(문서) |
| P3 | 패키지 | Wagtail 상한 | `requirements/base.txt:3` `wagtail>=2.16,<2.17` (설치 2.16.3) | 목표 8.1.1 | **막음** | 전체 | 확인(코드) |
| P4 | 패키지 | Wagtail 8.1이 요구하는 하위 패키지 | 설치판: modelcluster 5.3 · taggit 2.1.0 · treebeard 4.7.1 · django-filter 21.1 · draftjs-exporter 2.1.7 · beautifulsoup4 4.9.3 · Willow 1.4.1 · DRF 3.15.1 · Pillow 9.5.0 | Wagtail 8.1.1 요구: `django-modelcluster>=6.5,<7` · `django-taggit>=5.0,<7` · `django-treebeard>=4.8,<6` · `django-filter>=23.3` · `draftjs_exporter>=7.3,<8` · `beautifulsoup4>=4.13.3` · `Willow>=1.11,<2` · `djangorestframework>=3.18,<4` · `Pillow>=9.1`. 새로 추가: `django-ninja`, `pydantic`, `laces`, `django-tasks`, `modelsearch`, `swapper`, `django-permissionedforms` | 설치 시 함께 올라가야 함. P3 상한을 풀면 pip가 함께 맞춘다. | §2 태그(taggit), §8 API(DRF), §5 검색(modelsearch) | 확인(문서) |
| P5 | 패키지 | django-debug-toolbar | `requirements/base.txt:5` `<4` (설치 3.8.1) · `settings/base.py:66`, `:78` · `urls.py:5`, `:24` | 3.8.1은 `django>=3.2.4`만 적혀 있고, Django 6을 언급한 3.x 릴리스는 없다. Django 6.0 지원은 **6.2.0**부터(최신 9.0.0, Django 5.2–6.1) | **막음** (상한 `<4`) | `/__debug__/` 경로 | 확인(문서) |
| P6 | 패키지 | wagtailfontawesome | `requirements/base.txt:4` `<1.2` (설치 1.1.4) · `settings/base.py:65` | 최신 1.2.1(2020-01). 요구 범위는 `wagtail>=1.4.0`뿐이라 **설치는 된다**. 하지만 설치된 코드 `.venv/…/wagtailfontawesome/wagtail_hooks.py:11` `from wagtail.core import hooks`가 실패하면 `:13` `wagtail.wagtailcore`로 넘어가는데, 둘 다 Wagtail 5.0에서 없어졌다. `:2` `pkg_resources`는 지금도 "제거 예정" 경고를 낸다(직접 실행해 확인) | **막음** (hooks import 실패로 기동 불가) | §0 아이콘 (T1 참고) | 확인(코드·문서). 1.2.1도 같은 import를 쓰는지는 추측 |
| P7 | 패키지 | django-dotenv | `requirements/base.txt:2` `==1.4.1` · `manage.py:5`, `:9` · `wsgi.py:12`, `:16` | 최신 1.4.2(2017). 분류자(classifier)는 Python 3.4까지만 적혀 있다. 설치된 `dotenv.py`는 `os`, `re`, `sys`, `warnings`만 import한다 | 낮음. 3.12에서 동작할 것 | 없음 | 확인(코드). 3.12 동작은 추측 |
| P8 | 패키지 | Elasticsearch | `requirements/production.txt:2` `elasticsearch==5.5.3` · `settings/production.py:51`, `:54` (`elasticsearch5`, `RequestsHttpConnection`) | ES 5·6 백엔드는 Wagtail 6.0에서 제거됐다. 지금 지원은 ES 7·8·9와 OpenSearch 2·3 | **막음** (`ELASTICSEARCH_ENDPOINT`를 설정했을 때만) | §5 검색 (운영) | 확인(문서) |
| P9 | 패키지 | 운영용 나머지 | `requirements/production.txt:7` whitenoise `<5.1` · `:8` boto3 1.9.189 · `:9` google-cloud-storage 1.20 · `:10` django-storages `<1.9` · `:12` botocore `<1.13` · `:5` uwsgi `<2.1` | whitenoise 최신 6.12.0은 Django 4.2–6.0 분류자. django-storages 최신 1.14.6. botocore 1.12.253과 elasticsearch 5.5.3은 `requires_python`이 비어 있다. uwsgi 최신 2.0.31은 범위 안 | 막음 가능 | §9 운영 환경의 이미지·정적 파일 | 판 번호는 확인(문서). Python 3.12·Django 6에서 실패하는지는 **추측** |
| C1 | 코드 | `wagtail.core` 삭제 | `settings/base.py:60` · `urls.py:9` · `base/blocks.py:3` · `base/models.py:16-17` · `blog/models.py:14-15` · `breads/models.py:10-11` · `locations/models.py:9`, `:11` · `base/templatetags/navigation_tags.py:3` · `search/views.py:5` · `base/management/commands/load_initial_data.py:8` | 3.0에서 `wagtail`로 이름이 바뀌었고, 5.0에서 옛 모듈이 제거됐다 | **막음** | 전체 | 확인(코드·문서) |
| C2 | 코드 | 마이그레이션 파일도 `wagtail.core`를 import | `base/migrations/0001_initial.py:8-9` · `base/migrations/0002_auto_20170329_0055.py:6-7` · `blog/migrations/0001_initial.py:10-11` · `blog/migrations/0003_auto_20170329_0055.py:6-7` · `breads/migrations/0001_initial.py:8-9` · `breads/migrations/0003_auto_20170329_0055.py:6-7` · `locations/migrations/0001_initial.py:9-10` · `locations/migrations/0003_auto_20170329_0055.py:6-7` | C1과 같음 (5.0에서 제거) | **막음** (`migrate`가 실패) | §9 데이터 | 확인(코드·문서) |
| C3 | 코드 | 편집 패널 import | `base/models.py:8-15`, `:19` · `blog/models.py:13`, `:16`, `:18` · `breads/models.py:7-8`, `:14` · `locations/models.py:10`, `:13` (`edit_handlers`, `StreamFieldPanel`, `ImageChooserPanel`, `SnippetChooserPanel`) | 3.0에서 `FieldPanel`로 대체됐고, 5.0에서 제거됐다 | **막음** | 전체 (모델을 불러오지 못함) | 확인(코드·문서) |
| C4 | 코드 | modeladmin | `settings/base.py:57` · `base/wagtail_hooks.py:1-2`, `:71-72` | 5.1에서 deprecated, **6.0에서 제거**. 외부 패키지 wagtail-modeladmin으로 분리됐다. 대체 수단인 SnippetViewSet으로 옮기면 같은 모델의 `@register_snippet`과 겹친다: `base/models.py:26`, `:85` · `breads/models.py:19`, `:40`, `:62` | **막음** | 관리자 화면만 (keep 범위 밖) | 확인(코드·문서). 이중 등록 충돌은 추측 |
| C5 | 코드 | 검색어 기록 모델 `Query` | `search/views.py:6`, `:38-41` · `urls.py:11` (검색 뷰를 import) | 5.0에서 `wagtail.contrib.search_promotions`로 옮겨졌다(이 앱은 이미 `settings/base.py:44`에 있음). 6.0 노트는 "더 이상 `wagtail.search`의 일부가 아니다"라고만 쓴다 | **막음** (urls가 불러오는 시점에 실패해 사이트 전체 기동 불가) | §5 검색 | 이동은 확인(문서). 6.0에서 옛 경로가 완전히 없어졌다는 문장은 노트에 없어 추측 |
| C6 | 코드 | `BASE_URL` 설정 | `settings/dev.py:8` · `settings/production.py:34` | 3.0에서 `WAGTAILADMIN_BASE_URL`로 이름이 바뀌었고, 5.0부터 "더 이상 인식되지 않는다" | 관리자 알림 메일 링크만 영향 | 없음 | 확인(문서) |
| C7 | 코드 | 검색 설정 `INDEX` | `settings/base.py:182` | 7.2에서 `INDEX_PREFIX`로 바뀌며 deprecated, 8.0에서 제거(Elasticsearch·OpenSearch 설명에서) | 낮음 | §5 검색 | 제거는 확인(문서). database 백엔드에 미치는 영향은 추측 |
| C8 | 코드 | 검색 백엔드 동작 변화 | `settings/base.py:179-184` (database 백엔드) · `search/views.py:17-34` · `load_initial_data.py:42` (`update_index`) | 7.2부터 검색이 외부 라이브러리 `modelsearch`로 처리된다. 7.4에서는 SQLite 랭킹이 추가됐다. 백엔드는 SQLite FTS5 기반 | **높음**. 결과 집합이나 순서가 달라질 수 있고, 인덱스를 다시 만들어야 한다 | §5 검색 | 변경 사실은 확인(문서). 결과가 실제로 달라지는지는 추측 |
| C9 | 코드 | Django 설정 제거 | `settings/base.py:152` `USE_L10N` · `settings/production.py:92` `STATICFILES_STORAGE` · `:101`, `:110` `DEFAULT_FILE_STORAGE` | `USE_L10N`은 5.0에서, 두 storage 설정은 5.1에서 제거됐다. 남겨 두면 에러가 나는지 무시되는지는 노트에 없다 | 중간. 운영에서 S3·GCS와 whitenoise 매니페스트가 적용되지 않을 수 있다 | §9 운영 이미지 · §2·§4 날짜와 시간 표기 | 제거는 확인(문서). 무시되는 동작은 추측 |
| C10 | 코드 | 기본 키 타입 | `settings/base.py:91` `DEFAULT_AUTO_FIELD = AutoField` | 6.0부터 기본값이 BigAutoField. 명시돼 있으면 영향 없음 | 없음 (안전) | §9 데이터 | 확인(코드·문서) |
| C11 | 코드 | 블로그 태그 정렬과 목록 순서 | `blog/models.py:206-210` (`order_by` 없음) · `:213-219` (`sorted(set(tags))`) · `:181-198` (태그 route) | taggit이 2.1.0에서 5.0 이상으로 올라간다(P4). route 데코레이터는 4.0 이후로도 제거 계획이 없다 | 중간 | §2 블로그 태그 | route는 확인(문서). 정렬과 순서가 바뀌는지는 추측 |
| C12 | 코드 | 문의 폼과 메일 | `base/models.py:330-367` · `settings/production.py:31` | Wagtail 8.0에서 폼 빌더 관리자 쪽이 바뀌었다(`submissions_list_view_class` 등). Django 6.0에서 메일 API가 현대화됐고, 위치 인자 사용은 deprecated다. URLField 기본 https 변경은 fixture에 URL 항목이 없어 해당 없음(`bakerydemo.json:56-116`, 항목 종류 singleline·email·dropdown·multiline) | 중간 | §6 문의 | 변경 사실은 확인(문서·코드). 사용자 화면에 미치는 영향은 추측 |
| C13 | 코드 | 매장 영업 상태 판정 | `locations/models.py:185-197` (`datetime.now()`, 시간대 없음) · `settings/base.py:148`, `:154` | 업그레이드로 바뀌는 문서 항목 없음 | 낮음. 경고를 정리하다 `timezone.now()`로 바꾸면 판정 시각이 달라진다 | §4 매장 | 확인(코드) |
| T1 | 템플릿 | 아이콘 CSS 태그 | `templates/includes/head.html:30-31` (`{% load wagtailfontawesome %}`, `{% fontawesome_css %}`) · 아이콘 사용: `templates/includes/footer.html:9-27`, `templates/tags/breadcrumbs.html:11` | P6 때문에 패키지를 빼면 태그 라이브러리가 없어서 **모든 페이지가 템플릿 에러**가 난다. 대체 CSS 없이 태그만 지우면 아이콘이 사라진다 | **높음** | §0 공통 (푸터, 경로 표시 홈 아이콘) | 확인(코드). 화면 결과는 추측 |
| T2 | 템플릿 | userbar | `templates/base.html:1`, `:8` | 7.3과 8.0에서 userbar 항목이 컴포넌트로 바뀌었다. 커스텀 hook이 없으면 해당 없음 | 낮음 (로그인한 편집자에게만 보임) | 범위 밖 | 확인(문서·코드) |
| T3 | 템플릿 | 블로그 태그 화면 렌더링 | `blog/models.py:198` (`page` 없이 `render`) · `templates/blog/blog_index_page.html` (`page.get_child_tags`) | 업그레이드로 바뀌는 문서 항목 없음. 지금 이미 태그 화면에서 태그 목록과 제목이 비어 나온다 | 없음 (현재 동작 유지) | §2 블로그 | 코드는 확인. 지금 화면에서 비어 나오는지는 추측 |
| T4 | 템플릿 | 임베드 블록 | `base/blocks.py:64-67` · `templates/blocks/embed_block.html` | 6.3과 6.4에서 일부 oEmbed 공급자가 제거됐다(polleverywhere, 그리고 없어진 공급자들) | 낮음 (YouTube는 해당 없음) | §0 본문 블록 | 변경은 확인(문서). 현재 데이터에 해당하는지는 추측 |
| F1 | 프런트 | ☰ 메뉴, 드롭다운 | `templates/base.html:42-43` (jQuery 1.12.4, Bootstrap 3 JS를 `static/`에 동봉) · `templates/includes/header.html` | 백엔드 업그레이드와 무관하다 | 없음 | §0 메뉴 | 확인(코드) |
| F2 | 프런트 | 이미지 렌디션 화질 | 이미지 태그 전부. 예: `templates/base/home_page.html` (`fill-1920x600`), `templates/blog/blog_index_page.html` (`fill-850x450-c50`) | 7.3에서 JPEG 기본 화질이 85에서 76으로 낮아졌다. 8.0에서는 AVIF·WebP를 PNG로 바꾸지 않는다(fixture 원본은 jpg·png) | 중간. 모든 화면의 이미지 화질과 용량이 달라진다 | §1 홈 · §2 · §3 · §4 · §7 갤러리 · §9 이미지 | 변경은 확인(문서). 화면 차이는 추측 |
| F3 | 프런트 | Google 지도 | `templates/locations/location_page.html` (Maps JS) · `locations/models.py:201-206` · `settings/base.py:176` | 업그레이드와 무관하다 | 없음 | §4 매장 | 확인(코드) |
| F4 | 프런트 | sitemap | `urls.py:21` · 지금 `GET /sitemap.xml`이 **200**으로 응답 (직접 실행해 확인) | Django 5.0에서 요청 밖에서 만든 sitemap의 기본 프로토콜이 https로 바뀌었다. Wagtail 8.1은 `WAGTAIL_I18N_ENABLED=True`(`settings/base.py:189`)이면 모든 locale의 페이지와 대체 언어 링크를 넣는다 | 낮음 | §8 sitemap | 변경은 확인(문서). 지금 데이터(번역 없음)에서 출력이 바뀌는지는 추측 |
| A1 | 프런트 (API) | `/api/v2/` | `api.py:14-16` · 모델에 `api_fields` 없음 | **8.1에서 v2 deprecation 예고**: 8.2부터 경고, 9.0에서 제거(8.0에서 v3 미리보기). 8.0에서 rich text의 HTML 직렬화가 추가됐다. DRF가 3.15.1에서 3.18 이상으로 올라간다(P4). meta 필드 변경은 노트에서 찾지 못했다 | **높음**. 응답 키와 값을 스냅샷으로 비교해야 한다 | §8 외부 연동 API | v2 일정은 확인(문서). 응답이 실제로 달라지는지는 추측 |
| D1 | 데이터 | fixture에 `locale` 없음 | `base/fixtures/bakerydemo.json:1517~` (페이지 31개에 `locale`·`translation_key` 필드 0개, 직접 확인) | **7.3에서 fixture의 `locale_id` 자동 채우기가 제거됐다.** 이제 fixture에 직접 적어야 한다 | **막음** (`load_initial_data`) | §9 데이터 | fixture 내용은 확인(코드), 변경은 확인(문서). 실패 형태는 추측 |
| D2 | 데이터 | fixture의 페이지 권한 | `base/fixtures/bakerydemo.json:1458` (`permission_type`) | 5.1에서 `permission` 외래키로 바뀌었고, **6.0에서 `permission_type` 필드가 제거됐다** | **막음** (`load_initial_data`) | §9 데이터 | 확인(코드·문서) |
| D3 | 데이터 | fixture의 검색어 기록 | `base/fixtures/bakerydemo.json:1142`, `:1149`, `:1156` (`wagtailsearch.query`, `querydailyhits`) | C5와 같다. 5.0에서 `copy_daily_hits_from_wagtailsearch` 명령이 제공됐다. `QueryDailyHits`가 옮겨졌는지는 노트에서 찾지 못했다 | **막음** (`load_initial_data`) | §9 데이터 · §5 검색어 기록 | 모델명은 확인(코드). 실패 여부는 추측 |
| D4 | 데이터 | StreamField 저장 형식 | 모델: `base/models.py:124`, `:174`, `:306`, `:350` · `blog/models.py:70` · `breads/models.py:101` · `locations/models.py:142`. fixture 본문은 JSON을 **문자열**로 담고 있다 | `use_json_field`는 **3.0**에서 도입됐고 5.0에서 필수가 됐다(5.0 이전 마이그레이션은 예외). 6.0부터는 효과가 없어 지워도 된다. 옛 마이그레이션을 고치라는 지시는 노트에 없다 | **높음**. JSON 칼럼으로 바꾸는 마이그레이션이 필요하다. `.travis.yml:24`의 `makemigrations --check`도 그 전까지 실패한다 | §9 데이터, 본문이 있는 모든 화면 | 확인(문서). 변환 중 손실이 생기는지, fixture 문자열이 제대로 읽히는지는 추측 |
| D5 | 데이터 | 초기 데이터 적재를 쓰는 곳 | `.travis.yml:25` · `app.json:12` · `docker-entrypoint.sh:16` | D1–D3 때문에 실패한다 | **막음** (새 환경 구성) | §9 데이터 | 확인(코드) |
| D6 | 데이터 | 페이지 트리와 URL | fixture 페이지 31개 · `blog/models.py:118-122` (태그 URL 조립) | 7.0에서 draft 검증이 바뀌었고, 8.1에서 자동 리다이렉트는 공개 페이지에만 만들어진다(관리자 쪽) | 낮음 | §9 데이터 · 모든 URL | 확인(문서). 사용자 영향은 추측 |

## keep.md 기능별 위험 요약

| keep.md | 위험 | 관련 행 |
|---|---|---|
| §0 공통 (메뉴·☰·검색창·경로 표시·푸터·메시지·404/500·본문 블록) | **높음**: 아이콘(T1) · 낮음: 임베드(T4) · 없음: 메뉴·☰(F1) | T1, T4, F1 |
| §1 홈 | 중간: 이미지 화질 | F2, D4 |
| §2 블로그 | 중간: 태그 정렬과 순서 | C11, T3, F2 |
| §3 빵 | 중간: 이미지 화질. 그 밖에 바뀌는 문서 항목 없음 | F2, D4 |
| §4 매장 | 낮음 | C13, F3 |
| §5 검색 | **높음** | C5, C7, C8, D3 |
| §6 문의 | 중간 | C12 |
| §7 갤러리·소개 | 중간: 이미지 화질 | F2 |
| §8 외부 연동 API·sitemap·문서 | **높음**: v2 API | A1, F4 |
| §9 데이터 | **막음**: fixture · **높음**: StreamField | D1–D6, C2 |

## 출처

- Wagtail 지원 표와 업그레이드 권고: https://docs.wagtail.org/en/stable/releases/upgrading.html
- Wagtail 릴리스 노트: https://docs.wagtail.org/en/stable/releases/ (읽은 판: 3.0, 4.0, 5.0, 5.1, 6.0–6.4, 7.0–7.4, 8.0, 8.1, 8.1.1) · 검색 백엔드: https://docs.wagtail.org/en/stable/topics/search/backends.html
- Django 릴리스 노트: https://docs.djangoproject.com/en/dev/releases/ (읽은 판: 5.0, 5.1, 5.2, 6.0)
- PyPI 메타데이터: `https://pypi.org/pypi/<패키지>/<판>/json` (wagtail 8.1.1·2.16.3, Django 6.0.11, wagtailfontawesome, django-dotenv, django-debug-toolbar 3.8.1, django-taggit, whitenoise, django-storages, elasticsearch 5.5.3, botocore 1.12.253, uwsgi) · debug-toolbar 변경 이력: https://django-debug-toolbar.readthedocs.io/en/latest/changes.html
- 읽지 않은 것: Wagtail 2.x·4.1·4.2·5.2 노트, Django 4.1·4.2 노트. 그래서 `STORAGES` 설정이 언제 도입됐는지는 이 문서에서 확인하지 않았다.
