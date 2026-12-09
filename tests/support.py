"""기능 중심 테스트의 바탕: 예제 데이터, 고정 시각, 기대값 비교.

- 데이터: 원본 서버와 같은 `load_initial_data`(fixture + 그림 + 검색 색인)를 테스트 DB에 넣는다.
  그림은 임시 폴더(MEDIA_ROOT)에 넣으므로 실제 `bakerydemo/media`와 DB `bakerydemodb`는 건드리지 않는다.
- 시각: 매장 영업 상태가 쓰는 현재 시각을 FIXED_NOW로 고정한다.
- 기대값: `tests/expected/<테스트 이름>.json`의 "observed"와 같아야 통과한다.
  기대값은 원본(legacy-start 코드 + .venv)에서만 `CAPTURE_EXPECTED=1`로 뜰 수 있고, 이미 있는 파일은 덮어쓰지 않는다.
"""
import contextlib
import datetime as _dt
import difflib
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from unittest import mock

from django.apps import apps
from django.conf import settings
from django.core.management import call_command
from django.test import Client, TestCase, override_settings

from tests.pages import Page as HtmlPage

TESTS_DIR = Path(__file__).resolve().parent
EXPECTED_DIR = TESTS_DIR / "expected"
REPO = TESTS_DIR.parent

# 원본 서버(runserver 127.0.0.1:8000)와 같은 주소로 요청한다. 예제 데이터의 Site도 이 주소다.
HOST = {"SERVER_NAME": "127.0.0.1", "SERVER_PORT": "8000"}

# 2026-12-07 월요일 12:00. 원본 is_open이 쓰는 것과 같이 시간대 없는 시각이다.
FIXED_NOW = _dt.datetime(2026, 12, 7, 12, 0, 0)

# 원본을 뜰 수 있는 판 — 이 판이 아니면 기대값을 쓰지 않는다.
ORIGINAL = {"python": (3, 10), "django": "4.0.10", "wagtail": "2.16.3", "tag": "legacy-start"}


class FixedDatetime(_dt.datetime):
    """now()만 고정한 datetime. 매장 모델이 쓰는 `datetime` 이름 자리에 끼운다."""
    fixed = FIXED_NOW

    @classmethod
    def now(cls, tz=None):
        return cls.fixed if tz is None else cls.fixed.replace(tzinfo=tz)


def model(*labels):
    """앱 레지스트리에서 모델을 찾는다(판이 올라가 앱 이름이 바뀐 모델은 이름을 여럿 준다)."""
    for label in labels:
        try:
            return apps.get_model(label)
        except LookupError:
            continue
    raise LookupError("모델을 찾지 못함: %s" % ", ".join(labels))


_capture_checked = None


def _capture_problems():
    """원본 환경이 아니면 무엇이 다른지 돌려준다(비어 있으면 원본)."""
    import django
    import wagtail
    problems = []
    if sys.version_info[:2] != ORIGINAL["python"]:
        problems.append("Python %s.%s (원본 3.10)" % sys.version_info[:2])
    if django.get_version() != ORIGINAL["django"]:
        problems.append("Django %s (원본 %s)" % (django.get_version(), ORIGINAL["django"]))
    if wagtail.__version__ != ORIGINAL["wagtail"]:
        problems.append("Wagtail %s (원본 %s)" % (wagtail.__version__, ORIGINAL["wagtail"]))
    app_paths = ["bakerydemo", "manage.py", "requirements"]
    diff = subprocess.run(["git", "diff", "--quiet", ORIGINAL["tag"], "--"] + app_paths, cwd=REPO)
    if diff.returncode != 0:
        problems.append("앱 코드가 %s와 다름" % ORIGINAL["tag"])
    extra = subprocess.run(["git", "ls-files", "--others", "--exclude-standard", "--"] + app_paths,
                           cwd=REPO, capture_output=True, text=True).stdout.strip()
    if extra:
        problems.append("앱 폴더에 git에 없는 파일이 있음: %s" % extra.splitlines()[0])
    return problems


def _plain(value):
    """JSON으로 한 번 오가게 해 튜플 · 집합 차이를 없앤다."""
    return json.loads(json.dumps(value, ensure_ascii=False, default=str))


class KeepTestCase(TestCase):
    """keep.md 한 줄 = 테스트 하나. 테스트마다 self.check(관찰한 것)으로 끝난다."""

    @classmethod
    def setUpClass(cls):
        cls._media = tempfile.mkdtemp(prefix="keep-media-")
        cls._settings = override_settings(
            MEDIA_ROOT=cls._media,
            WAGTAILEMBEDS_FINDERS=[{"class": "tests.fake_embed_finder.FakeFinder"}],
        )
        cls._settings.enable()
        cls._clock = mock.patch("bakerydemo.locations.models.datetime", FixedDatetime)
        cls._clock.start()
        super().setUpClass()

    @classmethod
    def tearDownClass(cls):
        try:
            super().tearDownClass()
        finally:
            cls._clock.stop()
            cls._settings.disable()
            shutil.rmtree(cls._media, ignore_errors=True)

    @classmethod
    def setUpTestData(cls):
        with contextlib.redirect_stdout(io.StringIO()):
            call_command("load_initial_data")

    def setUp(self):
        self.client = Client(**HOST)
        FixedDatetime.fixed = FIXED_NOW

    # --- 읽기 ---
    def read(self, path, **kwargs):
        response = self.client.get(path, **kwargs)
        self.last_response = response
        body = response.content.decode("utf-8") if not response.streaming else ""
        return HtmlPage(body)

    def api(self, path):
        response = self.client.get(path)
        try:
            data = json.loads(response.content.decode("utf-8"))
        except ValueError:
            data = response.content.decode("utf-8")
        return {"status": response.status_code, "json": data}

    def dims(self, url):
        """그림 주소 → [가로, 세로, 요청한 크기]. 미디어 밖이면 주소를 그대로 둔다.

        요청한 크기(예: fill-1920x600)는 템플릿이 청한 값이고, 가로 · 세로는 실제로 받은 그림 크기다.
        원본 그림이 청한 크기보다 작으면 Wagtail은 키우지 않으므로 둘이 다를 수 있다.
        """
        from PIL import Image
        if url and url.startswith(settings.MEDIA_URL):
            path = Path(settings.MEDIA_ROOT) / url[len(settings.MEDIA_URL):]
            spec = re.search(r"\.((?:fill|width|height|max|min|scale)-\d+(?:x\d+)?)", url)
            if path.exists():
                with Image.open(path) as im:
                    return list(im.size) + [spec.group(1) if spec else "원본"]
            return ["없음", url]
        return ["바깥", url]

    def visible(self, items):
        """항목의 그림 주소를 그림 크기로 바꾼다(그림 파일 이름은 판마다 바뀔 수 있어서)."""
        out = []
        for item in items or []:
            if item[0] == "img":
                out.append(["img"] + self.dims(item[1]))
            else:
                out.append(list(item))
        return out

    def main_block(self, page):
        """첫 h1부터 푸터 링크(GitHub) 앞까지 — 머리글 메뉴와 푸터를 뺀 본문."""
        items, started = [], not any(i[0] == "h" and i[1] == 1 for i in page.items)
        for item in page.items:
            if not started:
                if item[0] == "h" and item[1] == 1:
                    started = True
                else:
                    continue
            if item[0] == "a" and (item[2] or "").startswith("https://github.com/wagtail"):
                break
            items.append(item)
        return self.visible(items)

    def file_sha256(self, name):
        from django.core.files.storage import default_storage
        with default_storage.open(name, "rb") as f:
            return hashlib.sha256(f.read()).hexdigest()

    # --- 비교 ---
    def check(self, observed, accepted=None):
        """관찰값을 기대값(원본 출력)과 비교한다.

        accepted: 사람이 받아들인 원본과의 차이. {키: 함수(기대값, 관찰값) -> (기대값, 관찰값)}.
        비교할 때만 그 키의 두 값을 함수로 고쳐 맞춘다. 기대값 파일은 바꾸지 않고, 뜨는 모드에서는 쓰지 않는다.
        근거는 notes/keep.md에 적는다.
        """
        global _capture_checked
        name = self._testMethodName
        path = EXPECTED_DIR / ("%s.json" % name)
        observed = _plain(observed)
        preview = os.environ.get("KEEP_PREVIEW_DIR")
        if preview:
            # 미리 보기: 기대값 폴더 밖에 관찰값만 써 본다(기대값을 뜨기 전에 사람이 · Claude가 눈으로 확인하는 용도).
            Path(preview).mkdir(parents=True, exist_ok=True)
            (Path(preview) / ("%s.json" % name)).write_text(
                json.dumps(observed, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
            return
        if os.environ.get("CAPTURE_EXPECTED") == "1":
            if _capture_checked is None:
                _capture_checked = _capture_problems()
            if _capture_checked:
                self.fail("원본 환경이 아니라 기대값을 쓰지 않는다: " + "; ".join(_capture_checked))
            if path.exists():
                self.fail("기대값이 이미 있다(덮어쓰지 않는다): %s" % path.name)
            EXPECTED_DIR.mkdir(exist_ok=True)
            doc = (self._testMethodDoc or "").strip().splitlines()[0] if self._testMethodDoc else ""
            path.write_text(json.dumps({"test": name, "keep": doc, "observed": observed},
                                       ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
            return
        if not path.exists():
            self.fail("기대값 파일이 없다: tests/expected/%s" % path.name)
        expected = json.loads(path.read_text(encoding="utf-8"))["observed"]
        for key, adjust in (accepted or {}).items():
            if key not in expected or key not in observed:
                self.fail("받아들인 차이의 키가 없다: %s" % key)
            expected[key], observed[key] = adjust(expected[key], observed[key])
        if observed != expected:
            a = json.dumps(expected, ensure_ascii=False, indent=1).splitlines()
            b = json.dumps(observed, ensure_ascii=False, indent=1).splitlines()
            diff = list(difflib.unified_diff(a, b, "원본(기대값)", "지금", lineterm="", n=2))
            shown = "\n".join(diff[:60]) + ("\n… (%d줄 더)" % (len(diff) - 60) if len(diff) > 60 else "")
            self.fail("원본 출력과 다르다: tests/expected/%s\n%s" % (path.name, shown))
