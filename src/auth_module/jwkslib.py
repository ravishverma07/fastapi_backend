from datetime import datetime, timedelta

import aiohttp
from yarl import URL

from constant import AUTH0_URL

_cache: dict = {}
_cache_best_before = None
_cache_lifetime = timedelta(days=30)

jwks_url = URL(AUTH0_URL) / ".well-known" / "jwks.json"


async def get(kid):
    global _cache, _cache_best_before
    cur = _cache.get(kid)

    if cur and _cache_best_before and _cache_best_before > datetime.utcnow():
        return cur

    # Cache miss means - we go and get a new jwks object from .well_known
    async with aiohttp.ClientSession() as session:
        async with session.get(jwks_url) as r:
            json_response = await r.json()
    jwks = json_response
    _cache = {k["kid"]: k for k in jwks.get("keys")}
    _cache_best_before = datetime.utcnow() + _cache_lifetime

    return _cache.get(kid)
