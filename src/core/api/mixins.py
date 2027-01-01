from collections.abc import Sequence
from typing import Any, Protocol

from django.db.models import QuerySet
from rest_framework.request import Request


class BaseListAPIView(Protocol):
    @property
    def pagination_disabled(self) -> bool: ...

    @property
    def request(self) -> Request: ...

    def paginate_queryset(self, queryset: QuerySet | Sequence[Any]) -> Sequence[Any] | None: ...


class DisablePaginationWithQueryParamMixin:
    """Add ability to disable response pagination with `disable_pagination=True` query param."""

    @property
    def pagination_disabled(self: BaseListAPIView) -> bool:
        return str(self.request.query_params.get("disable_pagination", False)).lower() in [
            "true",
            "1",
        ]

    def paginate_queryset(self: BaseListAPIView, queryset: QuerySet | Sequence[Any]) -> Sequence[Any] | None:
        if self.pagination_disabled:
            return None

        return super().paginate_queryset(queryset)  # type: ignore[safe-super]
