from typing import Any, List, Optional, Set, Union

from sqlalchemy.engine import CursorResult, Result, Row
from sqlalchemy.ext.asyncio import AsyncConnection
from sqlalchemy.sql import Executable


class ConnectionCompatibilityWrapper:
    """Wraps AsyncConnection object into an Interface that was previously used by this project."""

    _used_queries: Set[str] = set()

    def __init__(self, async_connection: AsyncConnection, function_name: str):
        self._connection = async_connection

    async def _execute(self, query: Executable) -> Union[Result, CursorResult]:
        result = await self._connection.execute(query)
        return result

    async def commit(self) -> None:
        await self._connection.commit()

    async def rollback(self) -> None:
        await self._connection.rollback()

    async def execute(self, query: Executable) -> Any:
        """
        Insert/Update/Delete row to/from the database. Return last inserted primary key if INSERTing or value
        of first column & first row when SELECTing/RETURNING.

        Suitable for:
        * INSERT one row & get its PK or return one value (from RETURNING)
        * INSERT many rows & don't care for response (use fetch_all if you care)
        * UPDATE one row & return one column
        * UPDATE many rows & don't care for response (use fetch_all if you care)
        * DELETE one or many rows & don't care for response
        * SELECT single value like e.g. COUNT, EXISTS, etc.
        """
        result = await self._execute(query)
        assert isinstance(result, CursorResult)
        if result.returns_rows:
            value = result.scalar()
            if value is not None:
                return value
        if result.is_insert and len(result.inserted_primary_key):
            return result.inserted_primary_key[0]

    async def fetch_one(self, query: Executable) -> Optional[Row]:
        """
        Suitable for:

        * SELECT one row
        * INSERT one row & return many values (from RETURNING)
        * UPDATE one row & return many values (from RETURNING)
        """
        result = await self._execute(query)
        return result.fetchone()

    async def fetch_all(self, query: Executable) -> List[Row]:
        """
        Suitable for:

        * SELECT many rows
        * INSERT many rows & return a list of many values (from RETURNING)
        * UPDATE many rows & return a list of many values (from RETURNING)
        """
        result = await self._execute(query)
        return list(result.fetchall())
