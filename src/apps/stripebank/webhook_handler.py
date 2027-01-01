from collections.abc import Callable
from dataclasses import dataclass
from decimal import Decimal
from typing import ClassVar, Type

import sentry_sdk
import stripe

from apps.orders.models import Order
from apps.stripebank.bank import BaseStripeBank
from apps.stripebank.models import StripeNotification
from core.services import BaseService


@dataclass
class StripeWebhookHandler(BaseService):
    """Save stipe webhook events as StripeNotification.

    1. Events with their own handler are linked to order, and 'pament_intent' and 'amount' are set.
    2. Safe and low interested notifications are saved without being linked to an order.
    3. The remaining events are considered suspicious. Save them as safe ones and send sentry message.
    """

    webhook_event: stripe.Event
    bank: Type[BaseStripeBank]

    safe_low_interested_event_types: ClassVar[set[str]] = {
        "payment_intent.succeeded",
    }

    @property
    def handlers(self) -> dict[str, Callable]:
        return {
            "checkout.session.completed": self.checkout_session_completed,
            "charge.refunded": self.charge_refunded,
        }

    def act(self) -> None:
        if self.webhook_event.data.object["currency"] != self.bank.currency.lower():
            return

        handler = self.handlers.get(self.webhook_event.type, self.default_handler)
        handler(self.webhook_event)

    def default_handler(self, webhook_event: stripe.Event) -> None:
        StripeNotification.objects.create(
            stripe_id=webhook_event.data.object["id"],
            event_type=webhook_event.type,
            raw=webhook_event.to_dict(for_json=True),
        )

        if webhook_event.type not in self.safe_low_interested_event_types:
            sentry_sdk.capture_message(f"Suspicious Stripe event received: {webhook_event.type}")

    def checkout_session_completed(self, webhook_event: stripe.Event) -> None:
        stripe_checkout_event = webhook_event.data.object

        StripeNotification.objects.create(
            stripe_id=stripe_checkout_event["id"],
            order=Order.objects.get(slug=stripe_checkout_event["client_reference_id"]),
            event_type=webhook_event.type,
            amount=self.convert_amount(stripe_checkout_event["amount_total"]),
            payment_intent=stripe_checkout_event["payment_intent"],
            raw=webhook_event.to_dict(for_json=True),
        )

    def charge_refunded(self, webhook_event: stripe.Event) -> None:
        charge_refunded_event = webhook_event.data.object

        StripeNotification.objects.create(
            stripe_id=charge_refunded_event["id"],
            order=Order.objects.get(stripe_notifications__payment_intent=charge_refunded_event["payment_intent"]),
            event_type=webhook_event.type,
            amount=self.convert_amount(charge_refunded_event["amount_refunded"]),
            payment_intent=charge_refunded_event["payment_intent"],
            raw=webhook_event.to_dict(for_json=True),
        )

    def convert_amount(self, stripe_amount: int) -> Decimal:
        return Decimal(stripe_amount) / 100 * self.bank.get_currency_rate()
