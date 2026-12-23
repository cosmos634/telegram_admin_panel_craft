# Telegram Admin Panel Craft

Multi-channel Telegram publishing bot built with Aiogram 3, Supabase, Flask webhook and APScheduler.

## Features
- Admin-only Telegram control panel.
- Add channels using `/addchannel @username`; bot must be a channel administrator.
- Publish text, photo, video, audio, document, animation and voice.
- Add inline URL buttons (callback buttons are not used).
- Schedule posts; scheduled content and target channels persist in Supabase.
- Store each channel's Telegram message ID for every post delivery.
- Edit a published post's text/caption across its delivered channels with `/editpost POST_ID`.
- Hourly subscriber snapshots and 30-day growth comparison.
- Flask health endpoint for uptime monitoring.

## Setup
1. Create a Supabase project and run `schema.sql` in its SQL Editor.
2. Copy `.env.example` to `.env` and fill in the values.
3. Install dependencies: `pip install -r requirements.txt`.
4. Deploy to Render using `render.yaml`.

## Environment
- `BOT_TOKEN`: Telegram bot token.
- `ADMIN_IDS`: comma-separated numeric Telegram user IDs.
- `SUPABASE_URL` and `SUPABASE_SERVICE_ROLE_KEY`: Supabase project credentials.
- `WEBHOOK_BASE_URL`: public HTTPS Render URL, without trailing slash.
- `WEBHOOK_PATH`: webhook route, default `/telegram/webhook`.
- `WEBHOOK_SECRET`: secret token for Telegram webhook verification.
- `TIMEZONE`: default `Asia/Dushanbe`.

## Render
The configured start command uses one Gunicorn worker because the webhook event loop and in-memory FSM storage are process-local. Do not increase worker count without moving FSM state to persistent storage and separating the scheduler into a single worker.

Use UptimeRobot to monitor `https://YOUR-SERVICE.onrender.com/`.
The scheduled-post worker polls every 15 seconds. Subscriber counts are sampled hourly. The first 30-day growth figure becomes meaningful after a baseline snapshot and subsequent snapshots exist.

## Important
- The Supabase service-role key is server-only. Never commit `.env` or expose this key in a client app.
- Give the bot administrator rights in every channel, including permission to post and edit messages.
- Schedule times entered in the bot are interpreted in `TIMEZONE`.
- Current edit command changes text/caption; replacing media itself is not implemented yet.
- This initial version has not been deployed against your live Telegram/Supabase credentials. Configure secrets and test in a private test channel before production.
