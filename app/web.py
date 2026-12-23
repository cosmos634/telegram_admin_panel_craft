import logging
from aiohttp import web

logger = logging.getLogger("cosmos.web")


async def health(request: web.Request) -> web.Response:
    return web.json_response({"status": "ok"})
