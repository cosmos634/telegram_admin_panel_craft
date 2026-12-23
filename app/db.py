import httpx
from datetime import datetime, timezone, timedelta
from .config import settings

class Database:
    def __init__(self):
        self.client = httpx.AsyncClient(
            base_url=f"{settings.supabase_url}/rest/v1",
            headers={"apikey": settings.supabase_key, "Authorization": f"Bearer {settings.supabase_key}",
                     "Content-Type": "application/json"},
            timeout=httpx.Timeout(12.0, connect=5.0),
        )

    async def request(self, method, table, *, params=None, json=None, prefer=None):
        response = await self.client.request(method, f"/{table}", params=params, json=json,
                                             headers={"Prefer": prefer} if prefer else {})
        response.raise_for_status()
        return response.json() if response.content else []

    async def list_channels(self, active=True):
        params = {"select": "*", "order": "title.asc"}
        if active:
            params["is_active"] = "eq.true"
        return await self.request("GET", "channels", params=params)

    async def add_channel(self, chat_id, title, username):
        rows = await self.request("POST", "channels", json={
            "chat_id": chat_id, "title": title, "username": username, "is_active": True
        }, prefer="resolution=merge-duplicates,return=representation")
        return rows[0] if rows else None

    async def create_post(self, data):
        return (await self.request("POST", "posts", json=data, prefer="return=representation"))[0]

    async def get_post(self, post_id):
        rows = await self.request("GET", "posts", params={"select": "*", "id": f"eq.{post_id}", "limit": "1"})
        return rows[0] if rows else None

    async def update_post(self, post_id, data):
        return await self.request("PATCH", "posts", params={"id": f"eq.{post_id}"}, json=data,
                                  prefer="return=representation")

    async def add_delivery(self, post_id, channel_id, message_id, status="sent"):
        await self.request("POST", "post_deliveries", json={
            "post_id": post_id, "channel_id": channel_id, "telegram_message_id": message_id,
            "status": status, "sent_at": datetime.now(timezone.utc).isoformat()
        }, prefer="resolution=merge-duplicates,return=minimal")

    async def get_post_deliveries(self, post_id):
        return await self.request("GET", "post_deliveries", params={
            "select": "*,channels(*)", "post_id": f"eq.{post_id}", "status": "eq.sent"
        })

    async def pending_posts(self):
        now = datetime.now(timezone.utc).isoformat()
        return await self.request("GET", "posts", params={
            "select": "*", "status": "eq.scheduled", "scheduled_at": f"lte.{now}",
            "order": "scheduled_at.asc", "limit": "20"
        })

    async def save_snapshot(self, channel_id, count):
        await self.request("POST", "subscriber_snapshots", json={
            "channel_id": channel_id, "member_count": count
        }, prefer="return=minimal")

    async def subscriber_growth(self, channel_id):
        since = (datetime.now(timezone.utc) - timedelta(days=30)).isoformat()
        rows = await self.request("GET", "subscriber_snapshots", params={
            "select": "member_count,captured_at", "channel_id": f"eq.{channel_id}",
            "captured_at": f"gte.{since}", "order": "captured_at.asc", "limit": "1"
        })
        return rows[0]["member_count"] if rows else None

    async def close(self):
        await self.client.aclose()

db = Database()
