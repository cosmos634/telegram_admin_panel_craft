from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, ReplyKeyboardMarkup, KeyboardButton

def main_menu():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="📨 Yangi post"), KeyboardButton(text="🗓 Rejalashtirish")],
            [KeyboardButton(text="📊 Statistika"), KeyboardButton(text="📢 Kanallar")],
        ], resize_keyboard=True
    )

def channel_keyboard(channels):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=f"☑️ {c['title']}", callback_data=f"ch:{c['id']}")]
        for c in channels
    ])

def url_keyboard(buttons):
    rows = []
    for item in buttons:
        rows.append([InlineKeyboardButton(text=item["text"], url=item["url"])])
    return InlineKeyboardMarkup(inline_keyboard=rows) if rows else None
