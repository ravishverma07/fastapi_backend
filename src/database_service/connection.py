import inspect
import math
from contextlib import asynccontextmanager
from functools import lru_cache, wraps
from typing import Any, AsyncGenerator, Callable, Optional

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine, create_async_engine
from sqlalchemy.sql import Executable

from database_service.compatibility_wrapper import ConnectionCompatibilityWrapper


@lru_cache(maxsize=1)
def get_async_engine(
    app_name: str, worker_count: int, connection_string: str
) -> AsyncEngine:
    engine = create_async_engine(
        connection_string,
        connect_args={"server_settings": {"application_name": app_name}},
        pool_size=abs(math.ceil(worker_count / 5)) or 1,
        max_overflow=abs(worker_count) * 2,
        pool_pre_ping=True,
    )
    return engine


async def run_without_transaction(
    async_connection: AsyncConnection, statement: Executable
):
    """
    Run a statement without transaction.

    This is required by some commands, e.g. VACUUM and CREATE DATABASE

    See
    https://stackoverflow.com/a/57460267/11458991
    """
    await async_connection.execute(text("COMMIT"))
    await async_connection.execute(statement)


class DbInitiator:
    def __init__(
        self, application_name: str, consumer_worker_count: int, connection_string: str
    ):
        self._connection_string = connection_string.replace(
            "postgresql://", "postgresql+asyncpg://"
        )
        self._app_name = application_name
        self._worker_count = consumer_worker_count

    def __repr__(self):
        return (
            f"DbInitiator(app_name={self._app_name}, worker_count={self._worker_count})"
        )

    @asynccontextmanager
    async def connection_factory(
        self, *, function_name: Optional[str] = None
    ) -> AsyncGenerator[ConnectionCompatibilityWrapper, None]:
        engine = self.get_engine()
        async with engine.connect() as connection:
            try:
                yield ConnectionCompatibilityWrapper(  # NOSONAR
                    connection,
                    function_name=(
                        function_name if function_name is not None else "UNKNOWN"
                    ),
                )
                await connection.commit()
            finally:
                await connection.close()

    def database_connect(self, foo: Callable[..., Any]):
        @wraps(foo)
        async def inner(*args, **kwargs):
            signature = inspect.signature(foo).parameters
            passed_args = dict(zip(signature, args))
            if "db" in kwargs or "db" in passed_args:
                return await foo(*args, **kwargs)
            async with self.connection_factory(
                function_name=f"{foo.__module__}.{foo.__name__}"
            ) as connection:
                result = await foo(*args, db=connection, **kwargs)
                return result

        inner: foo  # type: ignore
        return inner

    def get_engine(self):
        return get_async_engine(
            self._app_name, self._worker_count, self._connection_string
        )
