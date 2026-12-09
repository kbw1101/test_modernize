"""keep.md의 한 줄 = 테스트 하나. 지키는 것은 「옳은 동작」이 아니라 원본(legacy-start)의 「지금 동작」이다.

- 기대값: tests/expected/<테스트 이름>.json (원본이 실제로 낸 출력, 고치지 않는다)
- 확인: 유저가 보는 글 · 순서 · 링크 · 그림 크기. 마크업 세부나 그림 파일 이름에는 기대지 않는다.
- `# 원본 버그(그대로 지킴)` 주석이 붙은 곳은 원본의 버그를 그대로 지키는 자리다.
- `# 부분 확인` 주석이 붙은 곳은 브라우저 없이 볼 수 없는 부분이 남은 자리다.
"""
import datetime as dt
import json
import re
from urllib.parse import parse_qsl, urlsplit

from django.conf import settings
from django.contrib.staticfiles import finders
from django.core import mail
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from django.test import Client, RequestFactory
from django.views import defaults

from tests import fake_embed_finder
from tests.pages import Page as HtmlPage
from tests.support import HOST, FixedDatetime, KeepTestCase, model

MENU = "Primary site navigation"
UTC = dt.timezone.utc

BLOG_URLS = ["/blog/wild-yeast/", "/blog/bread-circuses/", "/blog/icelandic-baking/",
             "/blog/joy-baking-soda/", "/blog/sliced-bread/", "/blog/desserts-benefits/"]
BREAD_URLS = ["/breads/anadama-bread/", "/breads/anpan/", "/breads/appam-hoppers/", "/breads/arepa/",
              "/breads/bagel/", "/breads/baguette-french-stick-french-bread/", "/breads/bammy/",
              "/breads/bazin/", "/breads/bhakri/", "/breads/black-bread/", "/breads/bolani/"]
LOCATION_URLS = ["/locations/new-york/", "/locations/reykjavik/", "/locations/london/",
                 "/locations/wellington/", "/locations/hofn/", "/locations/akranes/"]
EMBED_URL = "https://www.youtube.com/watch?v=SGJFWirQ3ks"


def pages():
    return model("wagtailcore.Page").objects


def page_at(path):
    """사이트 주소(/breads/ 등) → 그 페이지(구체 모델)."""
    return pages().get(url_path="/home" + path).specific


# ---- 사람이 받아들인 원본과의 차이 (notes/keep.md §5 · §8, 2026-12-09) ----
# 원본 버그: Wagtail 2.16 SQLite 검색은 색인 결과를 object_id로만 이어 붙여, "bread"로 찾으면
# 이미지 #39 "Rye Bread"가 페이지 #39 Bagel로 잘못 이어졌다. 올린 뒤에는 이 버그가 없다.
# 그래서 원본 결과에서 Bagel(#39) 하나만 빼고 비교한다. 나머지는 원본 그대로 비교한다.
BUG_BAGEL_ID = 39


def without_rye_bread_bagel(expected, observed):
    """검색 화면: 원본 결과에서 "Bread Bagel"만 뺀다. 순서는 원본 그대로 비교한다."""
    return [t for t in expected if t != "Bread Bagel"], observed


def api_search_without_bagel(expected, observed):
    """API ?search=: 원본 결과에서 #39를 빼고 total_count를 하나 줄인다.
    순서는 검색 엔진의 순위라 판마다 다르므로 id 순으로 놓고, 항목의 키와 값은 그대로 비교한다."""
    def norm(resp, drop):
        body = resp["json"]
        if not isinstance(body, dict) or "items" not in body:
            return resp
        items = sorted((i for i in body["items"] if i["id"] not in drop), key=lambda i: i["id"])
        meta = dict(body["meta"], total_count=body["meta"]["total_count"] - (len(body["items"]) - len(items)))
        return {"status": resp["status"], "json": {"meta": meta, "items": items}}
    return norm(expected, {BUG_BAGEL_ID}), norm(observed, set())


def search_results(p):
    """검색 결과 한 줄 = [h4 글(꼬리표 + 제목), 그 안 링크 주소]."""
    out, last = [], None
    for item in p.items:
        if item[0] == "a":
            last = item
        elif item[0] == "h" and item[1] == 4:
            out.append([item[2], last[2] if last else None])
    return out


class KeepFeatureTests(KeepTestCase):

    # ---------- 공통 도우미 ----------
    def menu(self, path):
        return self.read(path).navs.get(MENU, {}).get("links", [])

    def h1(self, page):
        return [t for lvl, t in page.headings if lvl == 1]

    def status_and_title(self, urls):
        out = {}
        for url in urls:
            p = self.read(url)
            out[url] = [self.last_response.status_code, self.h1(p)]
        return out

    def add_breads(self, prefix, slug, n, intro):
        BreadPage = model("breads.BreadPage")
        for i in range(n):
            index = page_at("/breads/")
            index.add_child(instance=BreadPage(
                title="%s %02d" % (prefix, i + 1), slug="%s-%02d" % (slug, i + 1), live=True,
                first_published_at=dt.datetime(2030, 1, i + 1, 9, 0, tzinfo=UTC), introduction=intro))

    def set_about_blocks(self):
        image_id = model("wagtailimages.Image").objects.order_by("id").first().id
        about = page_at("/about/")
        about.body = json.dumps([
            {"type": "heading_block", "value": {"heading_text": "Heading size two", "size": "h2"}},
            {"type": "heading_block", "value": {"heading_text": "Heading size three", "size": "h3"}},
            {"type": "heading_block", "value": {"heading_text": "Heading size four", "size": "h4"}},
            {"type": "heading_block", "value": {"heading_text": "Heading default size", "size": ""}},
            {"type": "paragraph_block", "value": "<p>Paragraph with <b>rich</b> text.</p>"},
            {"type": "image_block", "value": {"image": image_id, "caption": "Caption text",
                                              "attribution": "Attribution text"}},
            {"type": "block_quote", "value": {"text": "Quote text", "attribute_name": "Mary Berry"}},
            {"type": "embed_block", "value": EMBED_URL},
        ])
        about.save()

    def contact_form(self, page):
        return next(f for f in page.forms if f["method"] == "post")

    def fill(self, form):
        data = {}
        for name, kind, value in form["fields"]:
            if not name or kind in ("submit", "button"):
                continue
            if name == "csrfmiddlewaretoken":
                data[name] = value
            elif kind == "email":
                data[name] = "visitor@example.com"
            elif kind == "select":
                data[name] = next((v for v in value if v), "")
            elif kind == "textarea":
                data[name] = "Hello bakery, I love bread."
            elif kind in ("checkbox", "radio"):
                data[name] = value or "on"
            else:
                data[name] = "Test Visitor"
        return data

    def make_document(self, filename):
        Document = model("wagtaildocs.Document")
        doc = Document(title="Test document")
        doc.file.save(filename, ContentFile(b"hello bakery\n"), save=False)
        doc.save()
        self.addCleanup(default_storage.delete, doc.file.name)
        return doc

    # ================= §0 모든 화면 공통 =================

    def test_s0_01_logo_goes_home(self):
        """§0 상단 로고 "The Wagtail Bakery"를 누르면 `/`로 간다."""
        out = {}
        for path in ["/", "/breads/", "/blog/wild-yeast/", "/search/?q=bread"]:
            out[path] = self.read(path).link_pairs(lambda t, h: t == "The Wagtail Bakery")
        self.check(out)

    def test_s0_02_top_menu_order(self):
        """§0 위 메뉴에 Breads · Locations · Blog · Gallery · Contact Us · About이 이 순서로 나온다. 메뉴에 넣도록 표시된 공개 페이지만 나온다."""
        out = {"예제 데이터": self.menu("/")}
        pages().filter(url_path="/home/about/").update(live=False)
        out["About을 내림"] = self.menu("/")
        pages().filter(url_path="/home/gallery/").update(show_in_menus=False)
        out["About을 내리고 Gallery를 메뉴에서 뺌"] = self.menu("/")
        self.check(out)

    def test_s0_03_menu_highlights_section(self):
        """§0 지금 보고 있는 섹션의 메뉴가 강조된다. 그 아래 페이지에 있을 때도 강조된다."""
        # 부분 확인: 강조는 CSS로만 보이므로, 메뉴 항목에 붙은 강조 표시(class)로 본다.
        out = {}
        for path in ["/", "/breads/", "/breads/bagel/", "/blog/wild-yeast/", "/about/"]:
            p = self.read(path)
            out[path] = [t for t, _h, cls, nav in p.links if nav == MENU and "active" in cls]
        self.check(out)

    def test_s0_04_menu_dropdown(self):
        """§0 하위 페이지가 메뉴에 표시돼 있으면 드롭다운이 생긴다. 지금 데이터에는 해당 페이지가 없지만 기능은 남아 있어야 한다."""
        out = {"예제 데이터": self.menu("/")}
        pages().filter(url_path="/home/blog/wild-yeast/").update(show_in_menus=True)
        out["블로그 글 wild-yeast를 메뉴에 표시"] = self.menu("/")
        self.check(out)

    def test_s0_05_mobile_menu_button(self):
        """§0 좁은 화면에서는 ☰ 단추로 메뉴가 열리고 닫힌다."""
        # 부분 확인: 열고 닫는 동작은 브라우저가 필요하다. 단추 글자와, 그 동작을 맡은 JS 파일이 실려 오는지까지 본다.
        p = self.read("/")
        scripts = [src for src, _text in p.scripts if src]
        self.check({
            "단추": p.buttons,
            "실리는 JS": scripts,
            "JS 파일이 있음": {src: bool(finders.find(src.replace("/static/", "", 1))) for src in scripts},
        })

    def test_s0_06_header_search_goes_to_search(self):
        """§0 헤더 검색창에 입력하면 `GET /search?q=…`로 이동한다."""
        p = self.read("/")
        first = self.client.get("/search?q=bread")
        followed = self.client.get("/search?q=bread", follow=True)
        result = HtmlPage(followed.content.decode("utf-8"))
        self.check({
            "헤더의 폼": p.forms,
            "/search?q=bread": [first.status_code, first.get("Location")],
            "따라간 뒤": [list(map(list, followed.redirect_chain)), followed.status_code,
                       [l for l in result.lines if l.startswith("You searched")]],
        })

    def test_s0_07_breadcrumbs(self):
        """§0 경로 표시(breadcrumb)는 홈 아이콘부터 상위 페이지들, 현재 페이지 순으로 나온다. 홈에서는 나오지 않는다."""
        out = {}
        for path in ["/", "/breads/", "/breads/bagel/", "/blog/wild-yeast/", "/locations/reykjavik/"]:
            out[path] = self.read(path).navs.get("breadcrumb")
        self.check(out)

    def test_s0_08_footer_links_and_text(self):
        """§0 푸터에 GitHub · Twitter · wagtail.org 링크가 있고, 그 밑에 관리자가 등록한 푸터 문구(FooterText)가 나온다."""
        out = {}
        for path in ["/", "/about/"]:
            p = self.read(path)
            # 푸터 = GitHub 링크부터 끝까지. 링크 글자가 없는(아이콘) 링크라 주소로 본다.
            start = next(i for i, it in enumerate(p.items) if it[0] == "a" and (it[2] or "").startswith("https://github.com/"))
            footer = p.items[start:]
            out[path] = {
                "푸터 링크": [[it[1], it[2]] for it in footer if it[0] == "a"],
                "푸터 글": [it[1] for it in footer if it[0] == "t"],
            }
        self.check(out)

    def test_s0_09_info_message(self):
        """§0 안내 메시지가 뜬다. 예: 없는 태그로 들어가면 "There are no blog posts tagged with …"가 나온다."""
        r = self.client.get("/blog/tags/no-such-tag/", follow=True)  # 리다이렉트 + 메시지(새 클라이언트, 한 번만 요청)
        p = HtmlPage(r.content.decode("utf-8"))
        again = self.read("/blog/")
        self.check({
            "없는 태그로 감": [list(map(list, r.redirect_chain)), [l for l in p.lines if "There are no" in l]],
            "다음 화면(메시지는 한 번만)": [l for l in again.lines if "There are no" in l],
        })

    def test_s0_10_custom_404_500(self):
        """§0 404와 500 화면이 커스텀 템플릿으로 나온다."""
        p404 = self.read("/no-such-page/")
        status404 = self.last_response.status_code
        r500 = defaults.server_error(RequestFactory(**HOST).get("/"))
        p500 = HtmlPage(r500.content.decode("utf-8"))
        self.check({"404": [status404, p404.lines], "500": [r500.status_code, p500.lines]})

    def test_s0_11_streamfield_blocks(self):
        """§0 본문(StreamField)의 블록 5종이 지금처럼 그려진다."""
        # 예제 데이터에는 제목 블록이 h3뿐이고 임베드가 없어, 소개 페이지에 블록 5종(제목은 h2·h3·h4·기본)을 넣는다.
        # 원본 버그(그대로 지킴): 제목 크기를 고르지 않은(기본) 제목 블록은 아무것도 그려지지 않는다(heading_block.html에 else가 없다).
        self.set_about_blocks()
        fake_embed_finder.CALLS.clear()
        p = self.read("/about/")
        self.check({
            "제목(수준, 글)": p.headings,
            "본문": self.main_block(p),
            "임베드 iframe": p.iframes,
        })

    # ================= §1 홈 =================

    def test_s1_01_home_hero(self):
        """§1 히어로 이미지(1920×600), 제목, 소개 문구(hero_text), CTA 버튼이 나온다. CTA는 연결된 페이지로 가고, 연결된 페이지가 없으면 글자만 나온다."""
        def hero():
            p = self.read("/")
            title = self.h1(p)[0]
            return {"첫 그림": self.dims(p.images[0]), "제목부터": self.visible(p.section(title, stop_at_any=True))}
        out = {"예제 데이터": hero()}
        model("base.HomePage").objects.update(hero_cta_link=None)
        out["CTA 연결 없음"] = hero()
        self.check(out)

    def test_s1_02_home_promo(self):
        """§1 프로모션 영역에 200×200 이미지, 제목, 리치텍스트가 나온다."""
        home = page_at("/").__class__.objects.get() if False else model("base.HomePage").objects.get()
        p = self.read("/")
        items = p.items
        idx = next(i for i, it in enumerate(items) if it[0] == "h" and it[2] == home.promo_title)
        before = [it for it in items[:idx] if it[0] == "img"][-1:]
        self.check({"그림": self.visible(before), "제목부터": self.visible(p.section(home.promo_title, stop_at_any=True))})

    def test_s1_03_home_featured_sections(self):
        """§1 추천 섹션 1은 4개, 섹션 2는 3개(소개 15단어 포함), 섹션 3은 6개를 보여 준다."""
        home = model("base.HomePage").objects.get()
        p = self.read("/")
        out = {}
        for n in (1, 2, 3):
            title = getattr(home, "featured_section_%d_title" % n)
            items = self.visible(p.section(title, level=2))
            out["섹션 %d: %s" % (n, title)] = {
                "사이트 안 링크 수(서로 다른 주소)": len({it[2] for it in items
                                                if it[0] == "a" and (it[2] or "").startswith("/") and it[2] != "/"}),
                "항목": items,
            }
        self.check(out)

    def test_s1_04_home_body(self):
        """§1 홈 본문(StreamField)이 나온다."""
        self.check(self.read("/").lines)

    # ================= §2 블로그 =================

    def test_s2_01_blog_list(self):
        """§2 목록은 작성일(date_published) 최신순이다. 각 항목에 이미지(850×450), 제목, 소개 15단어, 작성일, 작성자 이름(여러 명이면 쉼표로 구분)이 나온다."""
        p = self.read("/blog/")
        self.check({
            "글(링크 글자, 주소)": p.link_pairs(lambda t, h: (h or "").startswith("/blog/") and "/tags/" not in h and h != "/blog/"),
            "그림 크기": [self.dims(u) for u in p.images],
        })

    def test_s2_02_blog_tag_list(self):
        """§2 목록 위에 하위 글들의 태그 전체가 중복 없이 정렬돼 나온다."""
        self.check(self.read("/blog/").link_pairs(lambda t, h: "/tags/" in (h or "")))

    def test_s2_03_blog_tag_filter(self):
        """§2 `/blog/tags/<slug>/`로 가면 그 태그가 붙은 글만 남고, "Viewing all blog posts by <태그>"가 나온다."""
        # 원본 버그(그대로 지킴): 태그 화면은 page 없이 그려져 제목 · 소개 · 태그 목록이 비고, 글은 작성일이 아닌 트리 순서다.
        out = {}
        # 태그 링크는 끝에 /가 없어 한 번 301로 넘어간 뒤 화면이 나온다(이것도 지금 동작).
        for _text, href in self.read("/blog/").link_pairs(lambda t, h: "/tags/" in (h or "")):
            p = self.read(href, follow=True)
            out[href] = {
                "넘어감": [list(x) for x in self.last_response.redirect_chain],
                "상태": self.last_response.status_code,
                "Viewing 줄": [l for l in p.lines if l.startswith("Viewing all")],
                "제목": p.headings,
                "글": p.link_pairs(lambda t, h: (h or "").startswith("/blog/") and "/tags/" not in h and h != "/blog/"),
                "태그 링크": p.link_pairs(lambda t, h: "/tags/" in (h or "")),
            }
        self.check(out)

    def test_s2_04_blog_tag_redirects(self):
        """§2 없는 태그로 가거나 `/blog/tags/`로 가면 `/blog/`로 리다이렉트된다. 없는 태그일 때는 안내 메시지도 함께 나온다."""
        out = {}
        for path in ["/blog/tags/", "/blog/tags/no-such-tag/"]:
            r = Client(**HOST).get(path)
            followed = Client(**HOST).get(path, follow=True)
            p = HtmlPage(followed.content.decode("utf-8"))
            out[path] = {
                "응답": [r.status_code, r.get("Location")],
                "따라간 뒤 메시지": [l for l in p.lines if "There are no" in l],
            }
        self.check(out)

    def test_s2_05_blog_empty_message(self):
        """§2 글이 없으면 "Oh, snap. …" 문구가 나온다."""
        model("blog.BlogPage").objects.update(live=False)
        p = self.read("/blog/")
        self.check({
            "문구": [l for l in p.lines if "Oh, snap" in l],
            "글 링크": p.link_pairs(lambda t, h: (h or "").startswith("/blog/") and "/tags/" not in h and h != "/blog/"),
        })

    def test_s2_06_blog_detail(self):
        """§2 글 상세 화면에 히어로 이미지, 소개, 작성자 아바타(50×50)와 이름, 작성일, 본문, "Tagged with" 태그 버튼이 나온다. 태그 버튼을 누르면 태그 화면으로 간다."""
        out = {}
        for url in BLOG_URLS:
            p = self.read(url)
            tags = p.link_pairs(lambda t, h: "/tags/" in (h or ""))
            followed = None
            if tags:
                tp = self.read(tags[0][1], follow=True)
                followed = [self.last_response.status_code, [l for l in tp.lines if l.startswith("Viewing all")]]
            out[url] = {"본문": self.main_block(p), "첫 그림": self.dims(p.images[0]) if p.images else None,
                        "태그 버튼": tags, "첫 태그를 누름": followed}
        self.check(out)

    def test_s2_07_blog_urls(self):
        """§2 글 6개의 URL이 그대로다. 예: `/blog/wild-yeast/`"""
        self.check(self.status_and_title(BLOG_URLS))

    # ================= §3 빵 =================

    def test_s3_01_breads_list_paging(self):
        """§3 목록은 첫 게시일 최신순이고 한 페이지에 12개다. `?page=` 값이 숫자가 아니면 1쪽을, 범위를 넘으면 마지막 쪽을 보여 준다."""
        def breads(path):
            p = self.read(path)
            return p.link_pairs(lambda t, h: (h or "").startswith("/breads/") and h != "/breads/" and "?" not in h)
        out = {"예제 데이터 11개": breads("/breads/")}
        # 12개 경계를 넘기려고 빵 2개를 더해 13개로 만든다(첫 게시일 2030-01-01, 01-02).
        self.add_breads("Test Loaf", "test-loaf", 2, "Paging loaf.")
        for path in ["/breads/", "/breads/?page=2", "/breads/?page=abc", "/breads/?page=999"]:
            out["13개 " + path] = breads(path)
        self.check(out)

    def test_s3_02_breads_pagination_links(self):
        """§3 페이지 이동은 previous/next와 쪽 번호로 한다. 현재 쪽에는 링크가 없다."""
        # 원본 버그(그대로 지킴): 쪽 번호 링크가 `?page=&page=2` 꼴이다(앞의 빈 page는 query_string이 없어서 생김).
        self.add_breads("Test Loaf", "test-loaf", 2, "Paging loaf.")
        out = {}
        for path in ["/breads/", "/breads/?page=2"]:
            out[path] = self.read(path).navs.get("Pagination")
        self.check(out)

    def test_s3_03_bread_detail_meta(self):
        """§3 상세 화면에 원산지(Origin), 종류(Type), [추가] 재료 목록(Ingredients)이 나오고, 값이 없으면 그 항목은 숨겨진다."""
        def meta(url):
            # 항목 제목 다음 글 줄들(다음 제목이나 링크 앞까지). 항목이 숨겨지면 None.
            p = self.read(url)
            out = {}
            for label in ("Origin", "Type", "Ingredients"):
                sec = p.section(label, level=4, stop_at_any=True)
                if sec is None:
                    out[label] = None
                    continue
                lines = []
                for it in sec[1:]:
                    if it[0] == "a":
                        break
                    if it[0] == "t" and it[1] != label:
                        lines.append(it[1])
                out[label] = lines
            return out
        out = {url: meta(url) for url in BREAD_URLS}
        # 예제 데이터에는 재료가 붙은 빵이 없어, bagel에 재료 5개를 붙이고 anpan의 값을 모두 비운다.
        bagel = page_at("/breads/bagel/")
        bagel.ingredients.set(model("breads.BreadIngredient").objects.order_by("id"))
        bagel.save()
        BreadPage = model("breads.BreadPage")
        BreadPage.objects.filter(slug="anpan").update(origin=None, bread_type=None)
        out["bagel에 재료 5개"] = meta("/breads/bagel/")
        out["anpan 값 비움"] = meta("/breads/anpan/")
        self.check(out)

    def test_s3_04_bread_image_twice(self):
        """§3 상세 화면의 이미지(폭 500)가 화면 폭에 따라 위치를 바꿔 나온다."""
        # 부분 확인: 위치가 바뀌는 것은 CSS라 브라우저가 필요하다. 같은 그림이 두 자리에 나오는지와 크기까지 본다.
        out = {}
        for url in ["/breads/bagel/", "/breads/anpan/"]:
            out[url] = [self.dims(u) for u in self.read(url).images]
        self.check(out)

    def test_s3_05_bread_urls(self):
        """§3 빵 11개의 URL이 그대로다."""
        self.check(self.status_and_title(BREAD_URLS))

    # ================= §4 매장 =================

    def test_s4_01_locations_order(self):
        """§4 목록은 매장 이름(title) 알파벳순이다."""
        p = self.read("/locations/")
        self.check(p.link_pairs(lambda t, h: (h or "").startswith("/locations/") and h != "/locations/"))

    def test_s4_02_location_open_status(self):
        """§4 상세 화면 상단에 영업 상태 문구가 나온다: "This location is currently open" 또는 "Sorry, this location is currently closed"."""
        # 원본 버그(그대로 지킴): 요일 코드가 TUES · THUR로 저장돼 있어 화요일 · 목요일은 영업시간이 있어도 늘 닫힘으로 나온다.
        # 원본 버그(그대로 지킴): 'Closed?'(closed)를 켜도 시각이 있으면 열림으로 나온다(판정이 closed를 보지 않는다).
        # 판정 기준: 서버 로컬 시각, 시간대 없음. 레이캬비크(MON 09:00-18:00, TUES 09:00-20:00, WED 06:00-18:00, THUR 09:00-22:00, SUN 휴무).
        def status(when):
            FixedDatetime.fixed = when
            p = self.read("/locations/reykjavik/")
            return [l for l in p.lines if "currently" in l]
        cases = [
            ("월 08:59:59 (개점 1초 전)", dt.datetime(2026, 12, 7, 8, 59, 59)),
            ("월 09:00:00 (개점 시각)", dt.datetime(2026, 12, 7, 9, 0, 0)),
            ("월 12:00:00", dt.datetime(2026, 12, 7, 12, 0, 0)),
            ("월 18:00:00 (폐점 시각)", dt.datetime(2026, 12, 7, 18, 0, 0)),
            ("월 18:00:01 (폐점 1초 뒤)", dt.datetime(2026, 12, 7, 18, 0, 1)),
            ("월 18:01:00 (폐점 1분 뒤)", dt.datetime(2026, 12, 7, 18, 1, 0)),
            ("화 12:00 (TUES)", dt.datetime(2026, 12, 8, 12, 0, 0)),
            ("수 12:00", dt.datetime(2026, 12, 9, 12, 0, 0)),
            ("목 12:00 (THUR)", dt.datetime(2026, 12, 10, 12, 0, 0)),
            ("일 12:00 (휴무)", dt.datetime(2026, 12, 13, 12, 0, 0)),
        ]
        out = {label: status(when) for label, when in cases}
        reykjavik = page_at("/locations/reykjavik/")
        model("locations.LocationOperatingHours").objects.filter(location=reykjavik, day="MON").update(closed=True)
        out["월 12:00, 월요일 Closed? 켬"] = status(dt.datetime(2026, 12, 7, 12, 0, 0))
        self.check(out)

    def test_s4_03_location_hours(self):
        """§4 영업시간 목록이 나온다. 휴무일은 "Closed"로, 시각이 비어 있으면 그 자리만 비운다. `<time itemprop="openingHours">` 마크업도 유지한다."""
        out = {url: self.read(url).times for url in LOCATION_URLS}
        # 예제 데이터에는 휴무가 아닌데 시각이 빈 줄이 없어, 레이캬비크 수요일 개점 시각만 비운다.
        reykjavik = page_at("/locations/reykjavik/")
        model("locations.LocationOperatingHours").objects.filter(location=reykjavik, day="WED").update(opening_time=None)
        out["레이캬비크 수요일 개점 시각 비움"] = self.read("/locations/reykjavik/").times
        self.check(out)

    def test_s4_04_location_address(self):
        """§4 주소가 줄바꿈 그대로 나온다."""
        # 주소 뒤에 본문이 바로 이어져, 저장된 주소의 줄 수만큼 「Address」 다음 글 줄을 읽는다.
        out = {}
        for url in LOCATION_URLS:
            n = len([l for l in page_at(url).address.splitlines() if l.strip()])
            sec = self.read(url).section("Address", level=3) or []
            lines = [it[1] for it in sec if it[0] == "t" and it[1] != "Address"]
            out[url] = {"저장된 줄 수": n, "화면": lines[:n]}
        self.check(out)

    def test_s4_05_location_map(self):
        """§4 [추가] lat_long 좌표로 Google 지도가 그려지고 마커가 찍힌다. 확대 수준은 15이고 스크롤 확대는 꺼져 있다."""
        # 부분 확인: 지도가 실제로 그려지는지는 브라우저와 Google이 필요하다. 지도에 넘기는 값까지 본다.
        out = {}
        for url in LOCATION_URLS:
            p = self.read(url)
            inline = "\n".join(text for src, text in p.scripts if not src and "google.maps" in text)
            out[url] = {
                "lat": re.findall(r"lat:\s*([-\d.]+)", inline),
                "lng": re.findall(r"lng:\s*([-\d.]+)", inline),
                "zoom": re.findall(r"zoom:\s*(\d+)", inline),
                "scrollwheel": re.findall(r"scrollwheel:\s*(\w+)", inline),
                "marker title": re.findall(r"title:\s*'([^']*)'", inline),
            }
        self.check(out)

    def test_s4_06_location_urls(self):
        """§4 매장 6곳의 URL이 그대로다. 예: `/locations/new-york/`의 제목은 "Hof"다."""
        self.check(self.status_and_title(LOCATION_URLS))

    # ================= §5 검색 =================

    def test_s5_01_search_targets(self):
        """§5 검색 대상은 블로그 글 · 빵 · 매장 세 종류뿐이고, 공개된 페이지만 나온다. 매장은 주소와 본문으로도 검색되고, 글과 빵은 본문으로도 검색된다."""
        queries = {
            "yeast (글 본문)": "yeast",
            "Laugavegur (매장 주소)": "Laugavegur",
            "sugar (매장 본문 제목 블록)": "sugar",
            "Bagel (빵 제목)": "Bagel",
            "Contact (대상 밖 페이지 제목)": "Contact",
            "Gallery (대상 밖 페이지 제목)": "Gallery",
        }
        out = {label: search_results(self.read("/search/", data={"q": q})) for label, q in queries.items()}
        pages().filter(url_path="/home/breads/bagel/").update(live=False)
        out["Bagel (bagel을 내림)"] = search_results(self.read("/search/", data={"q": "Bagel"}))
        self.check(out)

    def test_s5_02_search_labels(self):
        """§5 결과마다 앞에 "Blog post:", "Location:", "Bread"가 붙는다. "Bread"에는 콜론이 없는데, 이것도 지금 그대로 유지한다."""
        # 원본 버그(그대로 지킴): 빵 결과의 꼬리표는 콜론 없이 "Bread"다.
        out = {q: [t for t, _h in search_results(self.read("/search/", data={"q": q}))]
               for q in ("bread", "Iceland", "Bagel", "yeast")}
        self.check(out, accepted={"bread": without_rye_bread_bagel})

    def test_s5_03_search_link_and_description(self):
        """§5 결과마다 링크와 search_description이 나온다."""
        def block(q):
            p = self.read("/search/", data={"q": q})
            return self.main_block(p)
        out = {"Bagel (예제 데이터, 설명 없음)": block("Bagel")}
        # 예제 데이터에는 search_description이 없어 bagel에 넣는다.
        # 원본 버그(그대로 지킴): search_description을 |safe로 내보내 안의 HTML이 태그로 그려진다(글자로 보이지 않는다).
        pages().filter(url_path="/home/breads/bagel/").update(search_description="A <b>ring</b> shaped bread.")
        out["Bagel (설명 넣음)"] = block("Bagel")
        self.check(out)

    def test_s5_04_search_empty_messages(self):
        """§5 결과가 없으면 "No results found", 검색어가 없으면 "You didn’t search for anything!"이 나온다."""
        out = {}
        for path in ["/search/?q=zzzqqxx", "/search/", "/search/?q="]:
            out[path] = self.main_block(self.read(path))
        self.check(out)

    def test_s5_05_search_ten_per_page(self):
        """§5 한 페이지에 10개씩 나온다."""
        # 10개 경계를 넘기려고 "Test Loaf" 빵 12개를 더하고 "loaf"로 찾는다.
        self.add_breads("Test Loaf", "test-loaf", 12, "A searchable loaf.")
        out = {}
        for page in ["1", "2", "abc", "999"]:
            out["loaf, page=" + page] = search_results(self.read("/search/", data={"q": "loaf", "page": page}))
        self.check(out)

    def test_s5_06_search_records_hits(self):
        """§5 [추가] 검색어를 조회수에 기록한다."""
        Hits = model("wagtailsearch.QueryDailyHits", "wagtailsearchpromotions.QueryDailyHits")
        Query = model("wagtailsearch.Query", "wagtailsearchpromotions.Query")

        def total(q):
            return sum(h.hits for h in Hits.objects.filter(query__query_string=q))
        before = total("bagel")
        self.read("/search/", data={"q": "Bagel"})
        self.read("/search/", data={"q": "Bagel"})
        self.read("/search/", data={"q": ""})
        self.check({
            "bagel 조회수": [before, total("bagel")],
            "기록된 검색어": sorted(Query.objects.values_list("query_string", flat=True)),
        })

    # ================= §6 문의 =================

    def test_s6_01_contact_form_fields(self):
        """§6 관리자가 정의한 입력 항목 5개가 나오고, 필수 항목에는 `*` 표시가 붙는다. 도움말과 오류 메시지도 나온다."""
        p = self.read("/contact-us/")
        form = self.contact_form(p)
        fields = [[n, k, None if n == "csrfmiddlewaretoken" else v] for n, k, v in form["fields"]]
        empty = self.client.post("/contact-us/", {})
        ep = HtmlPage(empty.content.decode("utf-8"))
        self.check({
            "폼": {"method": form["method"], "action": form["action"], "fields": fields},
            "화면": self.main_block(p),
            "빈 채로 보냄": [empty.status_code, self.main_block(ep)],
        })

    def test_s6_02_contact_thanks_with_csrf(self):
        """§6 CSRF 토큰과 함께 POST로 보내면 감사 화면(thank_you_text)이 나온다."""
        c = Client(enforce_csrf_checks=True, **HOST)
        form = self.contact_form(HtmlPage(c.get("/contact-us/").content.decode("utf-8")))
        data = self.fill(form)
        without = c.post("/contact-us/", {k: v for k, v in data.items() if k != "csrfmiddlewaretoken"})
        ok = c.post("/contact-us/", data)
        self.check({
            "토큰 없이": without.status_code,
            "토큰과 함께": [ok.status_code, self.main_block(HtmlPage(ok.content.decode("utf-8")))],
        })

    def test_s6_03_contact_saved_and_mailed(self):
        """§6 [추가] 보낸 내용이 제출 기록(FormSubmission)으로 저장되고, 설정된 수신 주소로 이메일이 발송된다(발신 주소, 수신 주소, 제목 사용)."""
        Submission = model("wagtailforms.FormSubmission")
        before = Submission.objects.count()
        form = self.contact_form(self.read("/contact-us/"))
        mail.outbox = []
        self.client.post("/contact-us/", self.fill(form))
        latest = Submission.objects.order_by("-id").first()
        data = latest.form_data
        data = json.loads(data) if isinstance(data, str) else data
        self.check({
            "제출 수": [before, Submission.objects.count()],
            "저장된 내용": data,
            "메일": [[m.subject, m.from_email, list(m.to), m.body] for m in mail.outbox],
        })

    # ================= §7 기타 화면 =================

    def test_s7_01_gallery(self):
        """§7 갤러리 `/gallery/`: 선택한 컬렉션의 이미지가 285×200 썸네일과 제목으로 나온다."""
        self.check(self.main_block(self.read("/gallery/")))

    def test_s7_02_about(self):
        """§7 소개 `/about/`: 표준 페이지로 소개, 본문, 이미지가 나온다."""
        p = self.read("/about/")
        self.check({"본문": self.main_block(p), "그림": [self.dims(u) for u in p.images]})

    # ================= §8 외부 연동 API =================

    def test_s8_01_api_pages(self):
        """§8 `/api/v2/pages/` 목록과 `/api/v2/pages/<id>/` 상세 응답의 키 이름, 구조, 값이 그대로다."""
        # limit 최댓값(20)을 넘는 요청은 400이라, 그것도 그대로 기록하고 목록은 20개씩 넘겨 모은다.
        out = {"/api/v2/pages/": self.api("/api/v2/pages/"), "/api/v2/pages/?limit=50": self.api("/api/v2/pages/?limit=50")}
        details = {}
        for offset in (0, 20, 40):
            path = "/api/v2/pages/?limit=20&offset=%d" % offset
            out[path] = self.api(path)
            # 응답이 JSON이 아니면(예: HTML 404) 멈추지 않고 그대로 기록해, check()의 diff로 차이가 보이게 한다.
            body = out[path]["json"]
            items = body.get("items", []) if isinstance(body, dict) else []
            for item in items:
                details[str(item["id"])] = self.api("/api/v2/pages/%d/" % item["id"])
        out["상세"] = details
        self.check(out)

    def test_s8_02_api_query_params(self):
        """§8 쿼리 파라미터가 지금처럼 동작한다: `?type=blog.BlogPage`, `fields=`, `child_of=`, `limit`, `offset`, `order`, `search`. detail_url과 html_url의 호스트는 `127.0.0.1:8000` 사이트 설정을 따른다."""
        blog_id = page_at("/blog/").id
        paths = [
            "/api/v2/pages/?type=blog.BlogPage",
            "/api/v2/pages/?type=blog.BlogPage&fields=date_published",
            "/api/v2/pages/?type=breads.BreadPage&fields=*",
            "/api/v2/pages/?fields=_,title",
            "/api/v2/pages/?child_of=%d" % blog_id,
            "/api/v2/pages/?limit=5",
            "/api/v2/pages/?limit=5&offset=5",
            "/api/v2/pages/?order=title",
            "/api/v2/pages/?order=-first_published_at",
            "/api/v2/pages/?search=bread",
            "/api/v2/pages/?limit=abc",
        ]
        self.check({path.replace(str(blog_id), "<블로그 id>"): self.api(path) for path in paths},
                   accepted={"/api/v2/pages/?search=bread": api_search_without_bagel})

    def test_s8_03_api_images_documents(self):
        """§8 [추가] `/api/v2/images/`와 `/api/v2/documents/` 엔드포인트도 같은 규칙을 지킨다."""
        out = {"/api/v2/images/": self.api("/api/v2/images/"),
               "/api/v2/images/?limit=50": self.api("/api/v2/images/?limit=50")}
        details = {}
        for offset in (0, 20, 40):
            path = "/api/v2/images/?limit=20&offset=%d" % offset
            out[path] = self.api(path)
            for i in out[path]["json"].get("items", []):
                details[str(i["id"])] = self.api("/api/v2/images/%d/" % i["id"])
        out["이미지 상세"] = details
        out["/api/v2/documents/ (예제 데이터)"] = self.api("/api/v2/documents/")
        # 예제 데이터에는 문서가 없어 하나를 넣는다.
        doc = self.make_document("keep-api.txt")
        out["/api/v2/documents/ (문서 1개)"] = self.api("/api/v2/documents/")
        out["문서 상세"] = self.api("/api/v2/documents/%d/" % doc.id)
        self.check(out)

    def test_s8_04_sitemap(self):
        """§8 [추가] `/sitemap.xml`에 공개된 페이지 URL이 모두 나온다(검색엔진용)."""
        r = self.client.get("/sitemap.xml")
        body = r.content.decode("utf-8")
        self.check({
            "상태": r.status_code,
            "loc": re.findall(r"<loc>(.*?)</loc>", body),
            "lastmod": re.findall(r"<lastmod>(.*?)</lastmod>", body),
        })

    def test_s8_05_document_download(self):
        """§8 [추가] `/documents/<id>/<파일명>`으로 문서를 받을 수 있다."""
        # 예제 데이터에는 문서가 없어 하나를 넣는다.
        doc = self.make_document("keep-download.txt")
        name = doc.file.name.split("/")[-1]
        r = self.client.get("/documents/%d/%s" % (doc.id, name))
        content = b"".join(r.streaming_content) if r.streaming else r.content
        self.check({
            "주소": "/documents/<id>/%s" % name,
            "상태": r.status_code,
            "내용": content.decode("utf-8"),
            "Content-Disposition": r.get("Content-Disposition"),
        })

    def test_s8_06_external_calls(self):
        """§8 [추가] 외부 서비스 호출: Google Maps JS API(키는 settings), 본문 임베드 블록의 oEmbed 공급자 호출."""
        maps = {}
        for url in LOCATION_URLS:
            p = self.read(url)
            for src, _text in p.scripts:
                if src and "maps.googleapis.com" in src:
                    parts = urlsplit(src)
                    params = dict(parse_qsl(parts.query))
                    # 키 값 자체는 기대값에 옮기지 않고, settings의 키를 쓰는지만 본다.
                    if "key" in params:
                        params["key"] = ("settings.GOOGLE_MAP_API_KEY와 같음"
                                         if params["key"] == settings.GOOGLE_MAP_API_KEY else "settings와 다름")
                    maps.setdefault(url, []).append({"주소": "%s://%s%s" % (parts.scheme, parts.netloc, parts.path),
                                                     "파라미터": params})
        self.set_about_blocks()
        fake_embed_finder.CALLS.clear()
        self.read("/about/")
        self.check({"Google Maps": maps, "oEmbed 공급자에 요청한 URL": list(fake_embed_finder.CALLS)})

    # ================= §9 데이터 =================

    def test_s9_01_page_tree(self):
        """§9 페이지 31개의 트리, URL 경로, 공개 여부, 메뉴 표시 여부가 그대로다."""
        rows = []
        for p in pages().order_by("path"):
            rows.append([p.depth, p.url_path, p.live, p.show_in_menus, p.title,
                         "%s.%s" % (p.content_type.app_label, p.content_type.model)])
        self.check({"수": len(rows), "페이지": rows})

    def test_s9_02_images_and_collections(self):
        """§9 이미지 37개와 원본 파일, 컬렉션 4개가 그대로다."""
        images = []
        for im in model("wagtailimages.Image").objects.order_by("id"):
            images.append([im.title, im.file.name, self.file_sha256(im.file.name), im.width, im.height,
                           im.collection.name])
        collections = [[c.depth, c.name] for c in model("wagtailcore.Collection").objects.order_by("path")]
        self.check({"이미지 수": len(images), "이미지": images, "컬렉션 수": len(collections), "컬렉션": collections})

    def test_s9_03_related_data(self):
        """§9 그 밖의 연결 데이터가 그대로다: 태그 13개, 작성자 4명, 국가 25개, 빵 종류 18개, 재료 5개, 영업시간 42건, 푸터 문구, 문의 항목 5개."""
        def names(label):
            return sorted(str(o) for o in model(label).objects.all())
        hours = []
        for h in model("locations.LocationOperatingHours").objects.order_by("location__path", "sort_order", "id"):
            hours.append([h.location.title, h.day, str(h.opening_time), str(h.closing_time), h.closed])
        fields = []
        for f in model("base.FormField").objects.order_by("sort_order", "id"):
            fields.append([f.label, f.field_type, f.required, f.choices, f.default_value, f.help_text])
        out = {
            "태그": sorted(model("taggit.Tag").objects.values_list("name", flat=True)),
            "작성자": names("base.People"),
            "국가": names("breads.Country"),
            "빵 종류": names("breads.BreadType"),
            "재료": names("breads.BreadIngredient"),
            "영업시간": hours,
            "푸터 문구": [f.body for f in model("base.FooterText").objects.order_by("id")],
            "문의 항목": fields,
        }
        out["개수"] = {k: len(v) for k, v in out.items()}
        self.check(out)

    def test_s9_04_streamfield_pages_render(self):
        """§9 ⚠ StreamField 본문(홈, 글, 빵, 매장, 소개, 문의)이 마이그레이션 뒤에도 손실 없이 그려진다."""
        out = {}
        for url in ["/"] + BLOG_URLS + BREAD_URLS + LOCATION_URLS + ["/about/", "/contact-us/"]:
            p = self.read(url)
            out[url] = {"상태": self.last_response.status_code, "본문": self.main_block(p)}
        self.check(out)
