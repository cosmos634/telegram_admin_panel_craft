from aiogram import Bot
from aiogram.types import Message
from .db import db
from .keyboards import url_keyboard

async def publish_message(bot: Bot, post: dict, channels: list[dict], post_id: int):
    markup = url_keyboard(post.get("buttons") or [])
    sent = 0
    for channel in channels:
        chat_id = int(channel["chat_id"])
        kind = post["content_type"]
        text = post.get("text_content") or ""
        file_id = post.get("file_id")
        if kind == "text":
            msg = await bot.send_message(chat_id, text, reply_markup=markup)
        elif kind == "photo":
            msg = await bot.send_photo(chat_id, file_id, caption=text or None, reply_markup=markup)
        elif kind == "video":
            msg = await bot.send_video(chat_id, file_id, caption=text or None, reply_markup=markup)
        elif kind == "audio":
            msg = await bot.send_audio(chat_id, file_id, caption=text or None, reply_markup=markup)
        elif kind == "document":
            msg = await bot.send_document(chat_id, file_id, caption=text or None, reply_markup=markup)
        elif kind == "animation":
            msg = await bot.send_animation(chat_id, file_id, caption=text or None, reply_markup=markup)
        elif kind == "voice":
            msg = await bot.send_voice(chat_id, file_id, caption=text or None, reply_markup=markup)
        else:
            raise ValueError(f"Unsupported content type: {kind}")
        await db.add_delivery(post_id, int(channel["id"]), msg.message_id)
        sent += 1
    await db.update_post(post_id, {"status": "sent", "sent_at": "now()"})
    return sent

def extract_message(message: Message):
    if message.text:
        return {"content_type": "text", "text_content": message.text, "file_id": None}
    if message.photo:
        return {"content_type": "photo", "text_content": message.caption, "file_id": message.photo[-1].file_id}
    for kind in ("video", "audio", "document", "animation", "voice"):
        item = getattr(message, kind, None)
        if item:
            return {"content_type": kind, "text_content": message.caption, "file_id": item.file_id}
    return None
