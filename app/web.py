import logging

from flask import Flask, request, abort, jsonify
from aiogram.types import Update
from .config import settings

app = Flask(__name__)
_loop = None
_bot = None
_dispatcher = None

def configure(loop, bot, dispatcher):
    global _loop, _bot, _dispatcher
    _loop, _bot, _dispatcher = loop, bot, dispatcher

@app.get("/")
def health():
    return jsonify({"status": "ok"})

@app.post(settings.webhook_path)
def telegram_webhook():
    if not _loop or not _bot or not _dispatcher:
        abort(503)
    if request.headers.get("X-Telegram-Bot-Api-Secret-Token") != settings.webhook_secret:
        abort(403)
    payload = request.get_json(silent=True)
    if not payload:
        abort(400)
    try:
        update = Update.model_validate(payload, context={"bot": _bot})
        future = __import__("asyncio").run_coroutine_threadsafe(
            _dispatcher.feed_update(_bot, update), _loop
        )
        future.result(timeout=20)
    except Exception:
        app.logger.exception("TELEGRAM WEBHOOK ERROR")
        abort(500)
    return "", 200
