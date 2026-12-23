import asyncio
import logging

from aiohttp import web
from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.webhook.aiohttp_server import SimpleRequestHandler
from apscheduler.schedulers.asyncio import AsyncIOScheduler

from app.config import settings
from app.db import db
from app.handlers import router, scheduled_job, snapshot_job

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
logger = logging.getLogger("cosmos.bot")


def create_app() -> web.Application:
    settings.validate()
    if not settings.webhook_base_url or not settings.webhook_secret:
        raise RuntimeError("WEBHOOK_BASE_URL and WEBHOOK_SECRET are required")

    bot = Bot(settings.bot_token)
    dp = Dispatcher(storage=MemoryStorage())
    dp.include_router(router)

    app = web.Application()
    scheduler = AsyncIOScheduler(timezone=settings.timezone)

    async def health(request: web.Request) -> web.Response:
        return web.json_response({
            "status": "ok",
            "webhook": settings.webhook_path,
            "scheduler_running": scheduler.running,
        })

    async def on_startup(application: web.Application) -> None:
        webhook_url = f"{settings.webhook_base_url}{settings.webhook_path}"
        await bot.set_webhook(
            url=webhook_url,
            secret_token=settings.webhook_secret,
            allowed_updates=dp.resolve_used_update_types(),
            drop_pending_updates=False,
        )
        info = await bot.get_webhook_info()
        logger.info(
            "Webhook ready: url=%s pending=%s last_error=%s",
            info.url, info.pending_update_count, info.last_error_message,
        )

        scheduler.add_job(
            scheduled_job, "interval", seconds=15, args=[bot],
            max_instances=1, coalesce=True,
        )
        scheduler.add_job(
            snapshot_job, "interval", hours=1, args=[bot],
            max_instances=1, coalesce=True,
        )
        scheduler.start()
        logger.info("Bot startup complete.")

    async def on_cleanup(application: web.Application) -> None:
        if scheduler.running:
            scheduler.shutdown(wait=False)
        await db.close()
        await bot.session.close()
        logger.info("Bot resources closed.")

    app.router.add_get("/", health)
    SimpleRequestHandler(
        dispatcher=dp,
        bot=bot,
        secret_token=settings.webhook_secret,
    ).register(app, path=settings.webhook_path)
    app.on_startup.append(on_startup)
    app.on_cleanup.append(on_cleanup)
    return app


if __name__ == "__main__":
    web.run_app(create_app(), host="0.0.0.0", port=settings.port)
