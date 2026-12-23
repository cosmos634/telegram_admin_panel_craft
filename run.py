import asyncio
import threading
from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from app.config import settings
from app.handlers import router, scheduled_job, snapshot_job
from app.web import app, configure

def start_loop(loop):
    asyncio.set_event_loop(loop)
    loop.run_forever()

async def startup(bot, dp):
    await bot.set_webhook(
        url=f"{settings.webhook_base_url}{settings.webhook_path}",
        secret_token=settings.webhook_secret,
        allowed_updates=dp.resolve_used_update_types(),
        drop_pending_updates=False,
    )
    scheduler = AsyncIOScheduler(timezone=settings.timezone)
    scheduler.add_job(scheduled_job, "interval", seconds=15, args=[bot], max_instances=1, coalesce=True)
    scheduler.add_job(snapshot_job, "interval", hours=1, args=[bot], max_instances=1, coalesce=True)
    scheduler.start()
    return scheduler

settings.validate()
if not settings.webhook_base_url or not settings.webhook_secret:
    raise RuntimeError("WEBHOOK_BASE_URL and WEBHOOK_SECRET are required")

loop = asyncio.new_event_loop()
threading.Thread(target=start_loop, args=(loop,), daemon=True).start()
bot = Bot(settings.bot_token)
dp = Dispatcher(storage=MemoryStorage())
dp.include_router(router)
configure(loop, bot, dp)
scheduler = asyncio.run_coroutine_threadsafe(startup(bot, dp), loop).result(timeout=30)
