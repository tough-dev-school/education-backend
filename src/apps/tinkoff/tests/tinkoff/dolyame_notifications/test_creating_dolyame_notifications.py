from decimal import Decimal

import pytest

from apps.tinkoff.models import DolyameNotification
from core.test.api_client import DRFClient

pytestmark = [pytest.mark.django_db]


def test_data(api, order, notification, payment_schedule):
    api.post("/api/v2/banking/dolyame-notifications/", notification(status="approved", payment_schedule=payment_schedule), expected_status_code=200)

    notification = DolyameNotification.objects.last()

    assert notification.status == "approved"
    assert notification.order == order
    assert notification.amount == Decimal("10000.56")
    assert notification.residual_amount == Decimal("7500.42")
    assert notification.demo is False
    assert notification.client_info["first_name"] == "Иван"
    assert notification.client_info["last_name"] == "И."
    assert notification.client_info["phone"] == "+79003332211"
    assert notification.payment_schedule[0]["payment_date"] == "2020-11-20"
    assert notification.payment_schedule[0]["amount"] == 2500.14
    assert notification.payment_schedule[0]["status"] == "hold"


@pytest.mark.parametrize("status", ["rejected", "canceled", "committed", "refunded"])
def test_status(api, notification, status):
    api.post("/api/v2/banking/dolyame-notifications/", notification(status=status), expected_status_code=200)

    notification = DolyameNotification.objects.last()

    assert notification.status == status


def test_autocommit_is_sent(api, notification, order, respx_mock):
    respx_mock.post(url=f"https://partner.dolyame.ru/v1/orders/{order.slug}/commit").respond(json={})

    api.post("/api/v2/banking/dolyame-notifications/", notification(status="wait_for_commit"), expected_status_code=200)


@pytest.mark.parametrize("ip", ["91.194.226.1", "91.194.227.254", "91.218.132.1", "91.218.135.254", "212.233.80.1", "212.233.83.254"])
def test_bank_networks_are_allowed(notification, ip):
    client = DRFClient(anon=True, HTTP_X_FORWARDED_FOR=ip)

    client.post("/api/v2/banking/dolyame-notifications/", notification(status="approved"), expected_status_code=200)

    assert DolyameNotification.objects.count() == 1


@pytest.mark.parametrize("status", ["approved", "completed"])
def test_other_networks_are_refused(fake_client, notification, order, status):
    fake_client.post("/api/v2/banking/dolyame-notifications/", notification(status=status), expected_status_code=401)

    order.refresh_from_db()

    assert order.paid is None
    assert not DolyameNotification.objects.exists()


def test_refused_requests_are_reported_to_sentry(fake_client, notification, mocker):
    capture_message = mocker.patch("sentry_sdk.capture_message")

    fake_client.post("/api/v2/banking/dolyame-notifications/", notification(status="completed"), expected_status_code=401)

    assert "8.8.8.8" in capture_message.call_args.args[0]


def test_allowed_requests_are_not_reported(api, notification, mocker):
    capture_message = mocker.patch("sentry_sdk.capture_message")

    api.post("/api/v2/banking/dolyame-notifications/", notification(status="approved"), expected_status_code=200)

    capture_message.assert_not_called()
