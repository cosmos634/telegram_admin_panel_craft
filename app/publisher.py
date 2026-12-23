from datetime import datetime, timezone
from .db import db
from .keyboards import url_keyboard


def extract_message(message):
    """Convert an incoming Telegram message into the database post format."""
    text = message.text or message.caption or ""

    if message.text is not None:
        return {
            "content_type": "text",
            "text_content": message.text,
            "file_id": None,
            "buttons": [],
        }

    if message.photo:
        file_id = message.photo[-1].file_id
        content_type = "photo"
    elif message.video:
        file_id = message.video.file_id
        content_type = "video"
    elif message.audio:
        file_id = message.audio.file_id
        content_type = "audio"
    elif message.document:
        file_id = message.document.file_id
        content_type = "document"
    elif message.animation:
        file_id = message.animation.file_id
        content_type = "animation"
    elif message.voice:
        file_id = message.voice.file_id
        content_type = "voice"
    else:
        return None

    return {
        "content_type": content_type,
        "text_content": text,
        "file_id": file_id,
        "buttons": [],
    }


async def publish_message(bot, post, channels, post_id):
    markup = url_keyboard(post.get("buttons") or [])
    delivered = 0
    for channel in channels:
        chat_id = int(channel["chat_id"])
        kind, text, file_id = post["content_type"], post.get("text_content") or "", post.get("file_id")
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
            raise ValueError("Unsupported content type")
        await db.add_delivery(post_id, int(channel["id"]), msg.message_id)
        delivered += 1
    await db.update_post(post_id, {"status": "sent", "sent_at": datetime.now(timezone.utc).isoformat()})
    return delivered
