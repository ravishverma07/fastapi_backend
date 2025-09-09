import json
import logging
from typing import Dict, List, Optional, Tuple, Union

import sentry_sdk
import structlog
from fastapi.encoders import jsonable_encoder
from sentry_sdk.integrations.aiohttp import AioHttpIntegration
from sentry_sdk.integrations.sqlalchemy import SqlalchemyIntegration
from structlog.types import Processor

from easy_rent.config import APPLICATION_SETTINGS


def init(
    json_logging: bool = APPLICATION_SETTINGS.logging_settings.json_logging,
    json_pretty: bool = APPLICATION_SETTINGS.logging_settings.json_pretty,
    sentry_dsn: Optional[str] = APPLICATION_SETTINGS.sentry_dsn,
    sentry_environment: Optional[str] = APPLICATION_SETTINGS.environment.value,
    version: str = APPLICATION_SETTINGS.version,
    log_level: str = APPLICATION_SETTINGS.logging_settings.log_level,
):
    if json_logging and not structlog.is_configured():
        shared_processors: List[Processor] = [
            structlog.contextvars.merge_contextvars,
            structlog.stdlib.add_logger_name,
            structlog.stdlib.add_log_level,
            structlog.stdlib.PositionalArgumentsFormatter(),
            add_app_context,
            encode_extra,
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            structlog.processors.UnicodeDecoder(),
        ]
        wrap_for_formatter: List[Processor] = [
            structlog.stdlib.ProcessorFormatter.wrap_for_formatter
        ]

        structlog.configure(
            logger_factory=structlog.stdlib.LoggerFactory(),
            cache_logger_on_first_use=True,
            processors=shared_processors + wrap_for_formatter,
        )
        dumps_kwargs: Dict[str, Union[bool, int, Tuple]] = {"sort_keys": True}

        if json_pretty:
            dumps_kwargs["indent"] = 2
        else:
            dumps_kwargs["separators"] = (",", ":")

        formatter = structlog.stdlib.ProcessorFormatter(
            processor=structlog.processors.JSONRenderer(
                serializer=json.dumps, **dumps_kwargs
            ),
            foreign_pre_chain=shared_processors,
        )
        handler = logging.StreamHandler()
        handler.setFormatter(formatter)
        root_logger = logging.getLogger()
        root_logger.addHandler(handler)
        root_logger.setLevel(log_level)
    elif not json_logging:
        logging.basicConfig(
            level=log_level,
            format="[%(asctime)s] %(levelname)s:%(name)s:%(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )

    if sentry_dsn:
        sentry_sdk.init(
            dsn=sentry_dsn,
            environment=sentry_environment,
            release=version,
            integrations=[AioHttpIntegration(), SqlalchemyIntegration()],
        )


def add_app_context(logger, method_name, event_dict):
    record = event_dict.get("_record")

    if record is not None:
        extras = {
            k: v for k, v in record.__dict__.items() if k not in _standard_logger_fields
        }

        if extras:
            event_dict.setdefault("extra", {}).update(extras)

    return event_dict


def encode_extra(logger, method_name, event_dict):
    if "extra" in event_dict:
        jsonable_extra = {}
        for k, v in event_dict["extra"].items():
            try:
                jsonable_extra[k] = jsonable_encoder(v)
            except ValueError:
                jsonable_extra[k] = repr(v)
        event_dict["extra"] = jsonable_extra
    return event_dict


_standard_logger_fields = {
    "args",
    "created",
    "exc_info",
    "exc_text",
    "filename",
    "funcName",
    "levelname",
    "levelno",
    "lineno",
    "module",
    "msecs",
    "msg",
    "name",
    "pathname",
    "process",
    "processName",
    "relativeCreated",
    "stack_info",
    "thread",
    "threadName",
}


def getLogger(*args, **kwargs):  # noqa S1542  # NOSONAR
    if structlog.is_configured():
        return structlog.get_logger(*args, **kwargs)

    return logging.getLogger(*args, **kwargs)


get_logger = getLogger
