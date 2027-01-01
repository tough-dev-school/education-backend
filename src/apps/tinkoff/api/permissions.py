from ipaddress import ip_address, ip_network
from typing import Any

import sentry_sdk
from rest_framework import permissions
from rest_framework.request import Request
from rest_framework.views import APIView


class DolyameNetmaskPermission(permissions.BasePermission):
    """Allow webhooks only from the networks listed at https://dolyame.ru/develop/api/webhooks/"""

    message = "Dolyame requests are allowed only from the tbank network"

    networks = [
        ip_network("91.194.226.0/23"),
        ip_network("91.218.132.0/22"),
        ip_network("212.233.80.0/22"),
    ]

    def has_permission(self, request: Request, view: APIView, *args: Any, **kwargs: dict[str, Any]) -> bool:
        sender_ip = ip_address(request.META["REMOTE_ADDR"])

        if any(sender_ip in network for network in self.networks):
            return True

        sentry_sdk.capture_message(f"Dolyame notification refused, sender is not in the tbank network: {sender_ip}", level="error")

        return False
