import asyncio
import logging

from flask import Flask, request, abort, jsonify
from aiogram.types import Update

from .config import settings

app = Flask(__name__)
app.logger.setLevel(logging.INFO)

_loop = None
_bot = None
_dispatcher = None


def configure(loop, bot, dispatcher):
    global _loop, _bot, _dispatcher
    _loop, _bot, _dispatcher = loop, bot, dispatcher
    app.logger.info("Webhook handler configured; async loop running=%s", loop.is_running())


@app.get("/")
def health():
    return jsonify({
        "status": "ok",
        "webhook_handler_configured": bool(_loop and _bot and _dispatcher),
        "async_loop_running": bool(_loop and _loop.is_running()),
    })


@app.post(settings.webhook_path)
def telegram_webhook():
    app.logger.info(
        "Telegram webhook request received: path=%s content_type=%s content_length=%s",
        request.path,
        request.content_type,
        request.content_length,
    )

    if not _loop or not _bot or not _dispatcher or not _loop.is_running():
        app.logger.error("Webhook unavailable: bot, dispatcher, or async loop is not ready.")
        abort(503)

    secret_matches = (
        request.headers.get("X-Telegram-Bot-Api-Secret-Token") == settings.webhook_secret
    )
    if not secret_matches:
        app.logger.warning("Webhook rejected: secret token header did not match.")
        abort(403)

    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        app.logger.warning("Webhook rejected: request body was not a valid JSON object.")
        abort(400)

    update_id = payload.get("update_id")
    app.logger.info("Processing Telegram update_id=%s", update_id)

    try:
        update = Update.model_validate(payload, context={"bot": _bot})
        future = asyncio.run_coroutine_threadsafe(
            _dispatcher.feed_update(_bot, update), _loop
        )
        future.result(timeout=25)
    except Exception:
        app.logger.exception("TELEGRAM WEBHOOK ERROR update_id=%s", update_id)
        abort(500)

    app.logger.info("Telegram update processed successfully: update_id=%s", update_id)
    return "", 200
