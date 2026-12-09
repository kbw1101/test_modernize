from wagtail.api.v2.filters import OrderingFilter
from wagtail.api.v2.views import PagesAPIViewSet
from wagtail.api.v2.router import WagtailAPIRouter
from wagtail.images.api.v2.views import ImagesAPIViewSet
from wagtail.documents.api.v2.views import DocumentsAPIViewSet


class StableOrderingFilter(OrderingFilter):
    """
    `?order=` with id as the tie-breaker.

    Wagtail orders only by the requested fields, so pages that share a value
    (e.g. the same first_published_at) come back in whatever order the database
    picks. The original site (Wagtail 2.16 on SQLite) returned them in id order;
    adding id as the last ordering key keeps that order stable.
    """

    def filter_queryset(self, request, queryset, view):
        queryset = super().filter_queryset(request, queryset, view)
        order_param = request.GET.get("order")
        if not order_param or "random" in order_param.split(","):
            return queryset
        fields = list(queryset.query.order_by)
        if not any(f.lstrip("-") in ("id", "pk") for f in fields):
            queryset = queryset.order_by(*fields, "id")
        return queryset


class BakeryPagesAPIViewSet(PagesAPIViewSet):
    filter_backends = [
        StableOrderingFilter if backend is OrderingFilter else backend
        for backend in PagesAPIViewSet.filter_backends
    ]


# Create the router. "wagtailapi" is the URL namespace
api_router = WagtailAPIRouter('wagtailapi')

# Add the three endpoints using the "register_endpoint" method.
# The first parameter is the name of the endpoint (eg. pages, images). This
# is used in the URL of the endpoint
# The second parameter is the endpoint class that handles the requests
api_router.register_endpoint('pages', BakeryPagesAPIViewSet)
api_router.register_endpoint('images', ImagesAPIViewSet)
api_router.register_endpoint('documents', DocumentsAPIViewSet)
