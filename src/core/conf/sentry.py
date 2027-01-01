from core.conf.environ import env

SENTRY_DSN = env("SENTRY_DSN", cast=str, default="")

if not env("DEBUG") and SENTRY_DSN:
    import logging

    import sentry_sdk
    from sentry_sdk.integrations.celery import CeleryIntegration
    from sentry_sdk.integrations.django import DjangoIntegration
    from sentry_sdk.integrations.httpx import HttpxIntegration
    from sentry_sdk.integrations.logging import LoggingIntegration
    from sentry_sdk.integrations.redis import RedisIntegration

    sentry_sdk.init(
        dsn=SENTRY_DSN,
        integrations=[
            DjangoIntegration(),
            CeleryIntegration(),
            RedisIntegration(),
            HttpxIntegration(),
            LoggingIntegration(level=None, event_level=logging.ERROR),
        ],
        auto_session_tracking=False,
        release=env("RELEASE", cast=str, default="") or None,
        data_collection={  # credentials and personal data stay out of the events
            "cookies": {"mode": "off"},
            "database_query_data": False,
            "http_bodies": [],
            "queues": False,
            "stack_frame_variables": False,
            "user_info": False,
        },
    )
