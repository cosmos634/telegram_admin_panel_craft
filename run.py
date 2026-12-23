import asyncio
import logging
import threading

from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage
from apscheduler.schedulers.asyncio import AsyncIOScheduler

from app.config import settings
from app.handlers import router, scheduled_job, snapshot_job
from app.web import app, configure

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
logger = logging.getLogger("cosmos.bot")


def start_loop(loop):
    asyncio.set_event_loop(loop)
    loop.run_forever()


async def startup(bot, dp):
    webhook_url = f"{settings.webhook_base_url}{settings.webhook_path}"
    logger.info("Starting Telegram bot. Webhook endpoint: %s", settings.webhook_path)

    await bot.set_webhook(
        url=webhook_url,
        secret_token=settings.webhook_secret,
        allowed_updates=dp.resolve_used_update_types(),
        drop_pending_updates=False,
    )

    webhook_info = await bot.get_webhook_info()
    logger.info(
        "Webhook configured: url=%s pending_updates=%s last_error_date=%s last_error_message=%s",
        webhook_info.url,
        webhook_info.pending_update_count,
        webhook_info.last_error_date,
        webhook_info.last_error_message,
    )

    scheduler = AsyncIOScheduler(timezone=settings.timezone)
    scheduler.add_job(
        scheduled_job, "interval", seconds=15, args=[bot],
        max_instances=1, coalesce=True
    )
    scheduler.add_job(
        snapshot_job, "interval", hours=1, args=[bot],
        max_instances=1, coalesce=True
    )
    scheduler.start()
    logger.info("Scheduler started.")
    return scheduler


settings.validate()
if not settings.webhook_base_url or not settings.webhook_secret:
    raise RuntimeError("WEBHOOK_BASE_URL and WEBHOOK_SECRET are required")

logger.info(
    "Configuration validated. Admin count=%s timezone=%s webhook_path=%s",
    len(settings.admin_ids), settings.timezone, settings.webhook_path
)

loop = asyncio.new_event_loop()
threading.Thread(target=start_loop, args=(loop,), daemon=True, name="telegram-async-loop").start()

bot = Bot(settings.bot_token)
dp = Dispatcher(storage=MemoryStorage())
dp.include_router(router)
configure(loop, bot, dp)

try:
    scheduler = asyncio.run_coroutine_threadsafe(startup(bot, dp), loop).result(timeout=30)
except Exception:
    logger.exception("Bot startup failed while configuring Telegram webhook.")
    raise
