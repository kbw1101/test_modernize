"""가짜 oEmbed 공급자 — 테스트가 네트워크에 나가지 않게 한다.

`WAGTAILEMBEDS_FINDERS` 설정으로 끼운다(Wagtail이 문서로 열어 둔 확장 자리).
불린 URL을 CALLS에 남겨, 앱이 외부 공급자를 부르는지 확인한다.
"""
CALLS = []


class FakeFinder:
    def __init__(self, **options):
        pass

    def accept(self, url):
        return True

    def find_embed(self, url, max_width=None, max_height=None, **kwargs):
        CALLS.append(url)
        return {
            "title": "Fake embed title",
            "author_name": "Fake author",
            "provider_name": "FakeTube",
            "type": "video",
            "thumbnail_url": None,
            "width": 480,
            "height": 270,
            "html": '<iframe src="https://fake.example/embed?u=%s" title="Fake embed"></iframe>' % url,
        }
