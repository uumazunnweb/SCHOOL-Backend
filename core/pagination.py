from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response


class StandardPagination(PageNumberPagination):
    page_size = 25
    page_size_query_param = "page_size"
    max_page_size = 100

    def get_paginated_response(self, data):
        return Response({"results": data, "page": self.page.number,
                         "page_size": self.get_page_size(self.request), "total": self.page.paginator.count})


def paginate_list(request, items, serializer=None):
    """Paginate a python list / queryset with the standard envelope."""
    p = StandardPagination()
    page = p.paginate_queryset(items, request)
    data = serializer(page, many=True).data if serializer else page
    return p.get_paginated_response(data)
