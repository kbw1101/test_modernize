"""HTML을 유저가 보는 것(글 · 순서 · 링크 · 그림 · 폼)으로만 읽는다.

태그 구조나 클래스 이름 대신, 화면에 나오는 글과 그 순서를 꺼낸다.
그래서 마크업이 조금 바뀌어도 보이는 것이 같으면 결과가 같다.
"""
import re
from html.parser import HTMLParser

# 줄을 바꾸는 요소(화면에서 새 줄로 보이는 것)
_BLOCK = {
    "address", "article", "aside", "blockquote", "br", "dd", "div", "dl", "dt",
    "figcaption", "figure", "footer", "form", "h1", "h2", "h3", "h4", "h5", "h6",
    "header", "hr", "li", "main", "nav", "ol", "p", "section", "table", "td",
    "th", "tr", "ul", "button", "option", "select", "textarea", "iframe",
}
_HIDDEN = {"script", "style", "noscript", "template", "head", "title"}
_VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}
_URL_IN_STYLE = re.compile(r"url\(\s*['\"]?([^'\")]+)['\"]?\s*\)")


def _norm(text):
    return re.sub(r"\s+", " ", text).strip()


class Page(HTMLParser):
    """읽은 결과:

    - lines: 보이는 글 줄(순서대로)
    - items: 문서 순서대로 ('h', 수준, 글) · ('a', 글, 주소) · ('img', 주소) · ('t', 글 줄)
    - links: (글, 주소, 조상 요소들의 class 묶음, 속한 nav 이름)
    - headings: (수준, 글)
    - images: 그림 주소(img src, style의 background url) 순서대로
    - forms: {'method', 'action', 'fields': [(name, type, value)]}
    - navs: nav 이름(aria-label) → {'links': [(글, 주소)], 'lines': [글 줄]}
    - scripts: (src 또는 None, 안의 글)
    - times: (itemprop, datetime, 글)
    - iframes: src
    - buttons: 단추 글
    """

    def __init__(self, html):
        super().__init__(convert_charrefs=True)
        self.lines, self.items, self.links, self.headings = [], [], [], []
        self.images, self.forms, self.scripts, self.times, self.iframes, self.buttons = [], [], [], [], [], []
        self.navs = {}
        self._buf = []          # 지금 줄의 글 조각
        self._stack = []        # (tag, classes, nav 이름)
        self._hidden = 0
        self._link = None       # [글 조각들, href]
        self._heading = None    # [수준, 글 조각들]
        self._time = None
        self._button = None
        self._script = None
        self._form = None
        self._select = None
        self._textarea = None
        self.feed(html)
        self.close()
        self._flush()

    # --- 줄 다루기 ---
    def _flush(self):
        line = _norm("".join(self._buf))
        self._buf = []
        if line:
            self.lines.append(line)
            self.items.append(("t", line))
            nav = self._nav()
            if nav is not None:
                self.navs.setdefault(nav, {"links": [], "lines": []})["lines"].append(line)

    def _nav(self):
        for tag, _cls, nav in reversed(self._stack):
            if nav is not None:
                return nav
        return None

    def _classes(self):
        out = set()
        for _tag, cls, _nav in self._stack:
            out |= cls
        return out

    # --- 파서 ---
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in _HIDDEN:
            if tag == "script":
                self._script = [a.get("src"), []]
            if tag not in _VOID:
                self._hidden += 1
            return
        if self._hidden:
            return
        if tag in _BLOCK:
            self._flush()
        style = a.get("style") or ""
        for url in _URL_IN_STYLE.findall(style):
            self.images.append(url)
            self.items.append(("img", url))
        if tag == "a":
            if self._link is not None:      # 브라우저처럼, 안쪽 <a>가 바깥 <a>를 닫는다
                self._end_link()
            self._link = [[], a.get("href"), self._classes() | set((a.get("class") or "").split()), self._nav()]
        elif tag in ("h1", "h2", "h3", "h4", "h5", "h6"):
            self._heading = [int(tag[1]), []]
        elif tag == "img":
            src = a.get("src")
            if src:
                self.images.append(src)
                self.items.append(("img", src))
        elif tag == "iframe":
            self.iframes.append(a.get("src"))
        elif tag == "time":
            self._time = [a.get("itemprop"), a.get("datetime"), []]
        elif tag == "button":
            self._button = []
        elif tag == "form":
            self._form = {"method": (a.get("method") or "get").lower(), "action": a.get("action"), "fields": []}
            self.forms.append(self._form)
        elif tag == "input" and self._form is not None:
            self._form["fields"].append((a.get("name"), a.get("type") or "text", a.get("value")))
        elif tag == "textarea" and self._form is not None:
            self._form["fields"].append((a.get("name"), "textarea", None))
        elif tag == "select" and self._form is not None:
            self._select = [a.get("name"), []]
        elif tag == "option" and self._select is not None:
            self._select[1].append(a.get("value"))
        if tag not in _VOID:
            nav = None
            if tag == "nav":
                nav = a.get("aria-label") or "nav"
            self._stack.append((tag, set((a.get("class") or "").split()), nav))

    def handle_endtag(self, tag):
        if tag in _HIDDEN:
            if tag == "script" and self._script is not None:
                self.scripts.append((self._script[0], "".join(self._script[1])))
                self._script = None
            if self._hidden:
                self._hidden -= 1
            return
        if self._hidden:
            return
        if tag == "a" and self._link is not None:
            self._end_link()
        elif tag in ("h1", "h2", "h3", "h4", "h5", "h6") and self._heading is not None:
            text = _norm("".join(self._heading[1]))
            self.headings.append((self._heading[0], text))
            self.items.append(("h", self._heading[0], text))
            self._heading = None
        elif tag == "time" and self._time is not None:
            self.times.append((self._time[0], self._time[1], _norm("".join(self._time[2]))))
            self._time = None
        elif tag == "button" and self._button is not None:
            self.buttons.append(_norm("".join(self._button)))
            self._button = None
        elif tag == "form":
            self._form = None
        elif tag == "select" and self._select is not None and self._form is not None:
            self._form["fields"].append((self._select[0], "select", tuple(self._select[1])))
            self._select = None
        if tag in _BLOCK:
            self._flush()
        # 스택에서 같은 태그까지 꺼낸다(닫는 태그가 빠진 HTML도 견딘다)
        for i in range(len(self._stack) - 1, -1, -1):
            if self._stack[i][0] == tag:
                del self._stack[i:]
                break

    def _end_link(self):
        parts, href, cls, nav = self._link
        text = _norm("".join(parts))
        self.links.append((text, href, frozenset(cls), nav))
        self.items.append(("a", text, href))
        if nav is not None:
            self.navs.setdefault(nav, {"links": [], "lines": []})["links"].append((text, href))
        self._link = None

    def handle_data(self, data):
        if self._script is not None:
            self._script[1].append(data)
        if self._hidden:
            return
        self._buf.append(data)
        for holder in (self._link and self._link[0], self._heading and self._heading[1],
                       self._time and self._time[2], self._button):
            if holder is not None:
                holder.append(data)

    # --- 고르기 ---
    def link_pairs(self, pred=None):
        return [[t, h] for t, h, _c, _n in self.links if pred is None or pred(t, h)]

    def section(self, heading_text, level=None, stop_at_any=False):
        """그 제목에서 시작해, 같거나 높은 수준의 다음 제목 앞까지의 항목.
        stop_at_any=True이면 수준과 상관없이 다음 제목 앞에서 멈춘다."""
        out, start_level = None, None
        for item in self.items:
            if out is None:
                if item[0] == "h" and item[2] == heading_text and (level is None or item[1] == level):
                    out, start_level = [list(item)], item[1]
                continue
            if item[0] == "h" and (stop_at_any or item[1] <= start_level):
                break
            out.append(list(item))
        return out
