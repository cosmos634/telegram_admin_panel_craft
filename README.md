# Telegram Admin Panel Craft

Multi-channel Telegram publishing bot with scheduling and subscriber snapshots.

## Features
- Admin-only Telegram interface.
- Add channels with `/addchannel @username` (bot must be channel admin).
- Publish text, photo, video, audio, document, animation and voice.
- URL-only inline buttons (no callback buttons).
- Schedule posts and persist them in Supabase.
- Save per-channel Telegram message IDs for each delivery.
- Subscriber count snapshots and channel overview.

## Setup
1. Create a Supabase project and run `schema.sql` in SQL Editor.
2. Copy `.env.example` to `.env` and fill all values.
3. Install dependencies: `pip install -r requirements.txt`.
4. Deploy to Render with `render.yaml`, or run locally with a public HTTPS webhook URL.

Set `WEBHOOK_BASE_URL` to the Render service URL, without a trailing slash.
Set `WEBHOOK_SECRET` to a random secret (1-256 chars; Telegram accepts URL-safe characters).
Set `ADMIN_IDS` to comma-separated Telegram numeric user IDs.

## Deploy
Render start command: `gunicorn -w 1 --threads 8 -b 0.0.0.0:$PORT run:app`.
Use exactly one worker: in-memory FSM and the background event loop are process-local.
UptimeRobot can monitor `https://YOUR-SERVICE.onrender.com/`.

## Notes
- The Supabase service-role key is server-only. Never commit `.env`.
- Telegram bot must be administrator in every managed channel and have permission to post/edit messages.
- Scheduled timestamps entered in the bot are interpreted as UTC in this initial release.
- The scheduler polls every 15 seconds. For multi-instance deployment, move scheduling to a single dedicated worker or use a database lease.
