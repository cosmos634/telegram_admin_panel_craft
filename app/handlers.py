from datetime import datetime, timezone
from aiogram import Router, F, Bot
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, CallbackQuery
from .config import settings
from .db import db
from .keyboards import main_menu, channel_keyboard
from .publisher import extract_message, publish_message
from .states import PostFlow

router = Router()

def is_admin(user_id: int) -> bool:
    return user_id in settings.admin_ids

@router.message(~F.from_user.id.in_(settings.admin_ids))
async def reject_non_admin(message: Message):
    await message.answer("⛔ Ruxsat yo‘q.")

@router.message(CommandStart())
async def start(message: Message):
    if is_admin(message.from_user.id):
        await message.answer("COSMOS • Channel Control\nBoshqaruv paneli tayyor.", reply_markup=main_menu())

@router.message(Command("addchannel"))
async def add_channel(message: Message, bot: Bot):
    parts = (message.text or "").split(maxsplit=1)
    if len(parts) != 2:
        return await message.answer("Foydalanish: /addchannel @kanal")
    try:
        chat = await bot.get_chat(parts[1])
        member = await bot.get_chat_member(chat.id, bot.id)
        if member.status not in ("administrator", "creator"):
            return await message.answer("Bot avval kanalga administrator qilinishi kerak.")
        await db.add_channel(chat.id, chat.title or str(chat.id), chat.username)
        await message.answer(f"✅ Kanal qo‘shildi: {chat.title}")
    except Exception:
        await message.answer("Kanalni tekshirib bo‘lmadi. Bot admin ekanini va username to‘g‘riligini tekshiring.")

@router.message(F.text == "📢 Kanallar")
async def channels(message: Message):
    items = await db.list_channels()
    if not items:
        return await message.answer("Kanallar yo‘q. /addchannel @username")
    lines = [f"• {c['title']} — <code>{c['chat_id']}</code>" for c in items]
    await message.answer("\n".join(lines), parse_mode="HTML")

@router.message(F.text == "📊 Statistika")
async def statistics(message: Message, bot: Bot):
    channels = await db.list_channels()
    if not channels:
        return await message.answer("Hali kanal qo‘shilmagan.")
    lines = []
    for channel in channels:
        try:
            count = await bot.get_chat_member_count(int(channel["chat_id"]))
            await db.save_snapshot(int(channel["id"]), count)
            lines.append(f"• {channel['title']}: <b>{count:,}</b>")
        except Exception:
            lines.append(f"• {channel['title']}: ma’lumot olinmadi")
    await message.answer("📊 <b>Obunachilar</b>\n" + "\n".join(lines), parse_mode="HTML")

@router.message(F.text.in_({"📨 Yangi post", "🗓 Rejalashtirish"}))
async def new_post(message: Message, state: FSMContext):
    await state.clear()
    await state.update_data(schedule_requested=message.text == "🗓 Rejalashtirish")
    await state.set_state(PostFlow.content)
    await message.answer("Post matni yoki media fayl yuboring. Bekor qilish: /cancel")

@router.message(Command("cancel"))
async def cancel(message: Message, state: FSMContext):
    await state.clear()
    await message.answer("Bekor qilindi.", reply_markup=main_menu())

@router.message(PostFlow.content)
async def receive_content(message: Message, state: FSMContext):
    content = extract_message(message)
    if not content:
        return await message.answer("Text, rasm, video, audio yoki fayl yuboring.")
    await state.update_data(post=content)
    await state.set_state(PostFlow.buttons)
    await message.answer("URL tugma qo‘shasizmi? Format: Tugma matni | https://example.com\nTugma kerak bo‘lmasa: -")

@router.message(PostFlow.buttons)
async def receive_buttons(message: Message, state: FSMContext):
    raw = (message.text or "").strip()
    buttons = []
    if raw != "-":
        if "|" not in raw:
            return await message.answer("Format: Tugma matni | https://example.com")
        label, url = (part.strip() for part in raw.split("|", 1))
        if not label or not url.startswith(("https://", "http://")):
            return await message.answer("Tugma matni va to‘g‘ri http(s) URL kiriting.")
        buttons = [{"text": label[:64], "url": url}]
    data = await state.get_data()
    data["post"]["buttons"] = buttons
    channels = await db.list_channels()
    if not channels:
        await state.clear()
        return await message.answer("Avval /addchannel orqali kanal qo‘shing.")
    data["channels"] = [int(c["id"]) for c in channels]
    await state.update_data(**data)
    await state.set_state(PostFlow.schedule)
    await message.answer("Hozir yuborish uchun NOW yozing. Rejalashtirish uchun ISO sana kiriting: 2027-01-01 18:30")

@router.message(PostFlow.schedule)
async def finish_post(message: Message, state: FSMContext, bot: Bot):
    data = await state.get_data()
    raw = (message.text or "").strip()
    scheduled_at = None
    if raw.upper() != "NOW":
        try:
            scheduled_at = datetime.strptime(raw, "%Y-%m-%d %H:%M").replace(tzinfo=timezone.utc).isoformat()
        except ValueError:
            return await message.answer("Sana formati noto‘g‘ri. Masalan: 2027-01-01 18:30 yoki NOW")
    payload = data["post"]
    payload.update({
        "buttons": payload.get("buttons", []),
        "created_by": message.from_user.id,
        "status": "scheduled" if scheduled_at else "sending",
        "scheduled_at": scheduled_at,
        "target_channel_ids": data["channels"],
    })
    post = await db.create_post(payload)
    await state.clear()
    if scheduled_at:
        await message.answer(f"🗓 Post #{post['id']} rejalashtirildi: {scheduled_at}")
        return
    try:
        selected = [c for c in await db.list_channels() if int(c["id"]) in data["channels"]]
        count = await publish_message(bot, post, selected, int(post["id"]))
        await message.answer(f"✅ Post {count} ta kanalga yuborildi.")
    except Exception:
        await db.update_post(int(post["id"]), {"status": "failed"})
        await message.answer("Post yuborishda xatolik. Kanal huquqlari va media faylni tekshiring.")

async def scheduled_job(bot: Bot):
    for post in await db.pending_posts():
        await db.update_post(int(post["id"]), {"status": "sending"})
        try:
            targets = set(post.get("target_channel_ids") or [])
            channels = [c for c in await db.list_channels() if int(c["id"]) in targets]
            await publish_message(bot, post, channels, int(post["id"]))
        except Exception:
            await db.update_post(int(post["id"]), {"status": "failed"})
