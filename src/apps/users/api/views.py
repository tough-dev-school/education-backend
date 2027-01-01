from typing import Any

from django.core.exceptions import ImproperlyConfigured
from django.db.models import QuerySet
from drf_spectacular.utils import extend_schema
from rest_framework import authentication, permissions
from rest_framework.generics import GenericAPIView, ListAPIView
from rest_framework.request import Request
from rest_framework.response import Response

from apps.users.api import serializers
from apps.users.api.filtersets import UserFilterSet
from apps.users.models import User
from apps.users.services import UserUpdater
from core.current_user import get_current_user


class UserListView(ListAPIView):
    serializer_class = serializers.UserSerializer
    permission_classes = [permissions.IsAdminUser]
    filterset_class = UserFilterSet
    queryset = User.objects.all().order_by("-date_joined")
    authentication_classes = [
        authentication.SessionAuthentication,
        authentication.TokenAuthentication,
        # increasing security: no JWT auth here cuz LMS frontend does not need this view
    ]


class SelfView(GenericAPIView):
    serializer_class = serializers.UserSelfSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get(self, *args: Any) -> Response:
        """Fetch user data"""
        user = self.get_object()
        serializer = self.get_serializer(user)

        return Response(
            serializer.data,
            headers={
                "X-Request-IP": self.request.META["REMOTE_ADDR"],
                "X-Request-Country": self.request.country_code,  # type: ignore[attr-defined]
            },
        )

    @extend_schema(request=serializers.UserSelfUpdateSerializer)
    def patch(self, request: Request) -> Response:
        """Update user data"""
        user_updater = UserUpdater(
            user=self.get_object(),
            user_data=request.data,  # type: ignore[arg-type]
        )

        user = user_updater()

        return Response(
            self.get_serializer(user).data,
        )

    def get_object(self) -> User:
        user = get_current_user()
        if user is not None:
            return self.get_queryset().get(pk=user.pk)

        raise ImproperlyConfigured("This code should not be ran")

    def get_queryset(self) -> QuerySet[User]:
        return User.objects.filter(is_active=True)
