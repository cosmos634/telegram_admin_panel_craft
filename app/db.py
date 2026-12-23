import httpx
from .config import settings

class Database:
    def __init__(self):
        self.client = httpx.AsyncClient(
            base_url=f"{settings.supabase_url}/rest/v1",
            headers={
                "apikey": settings.supabase_key,
                "Authorization": f"Bearer {settings.supabase_key}",
                "Content-Type": "application/json",
            },
            timeout=httpx.Timeout(12.0, connect=5.0),
        )

    async def request(self, method: str, table: str, *, params=None, json=None, prefer=None):
        headers = {"Prefer": prefer} if prefer else {}
        response = await self.client.request(method, f"/{table}", params=params, json=json, headers=headers)
        response.raise_for_status()
        if not response.content:
            return []
        return response.json()

    async def list_channels(self, active=True):
        params = {"select": "*", "order": "title.asc"}
        if active:
            params["is_active"] = "eq.true"
        return await self.request("GET", "channels", params=params)

    async def add_channel(self, chat_id: int, title: str, username: str | None):
        rows = await self.request("POST", "channels", json={
            "chat_id": chat_id, "title": title, "username": username, "is_active": True
        }, prefer="resolution=merge-duplicates,return=representation")
        return rows[0] if rows else None

    async def create_post(self, data):
        rows = await self.request("POST", "posts", json=data, prefer="return=representation")
        return rows[0]

    async def update_post(self, post_id: int, data):
        return await self.request("PATCH", "posts", params={"id": f"eq.{post_id}"}, json=data, prefer="return=representation")

    async def add_delivery(self, post_id: int, channel_id: int, message_id: int, status="sent"):
        return await self.request("POST", "post_deliveries", json={
            "post_id": post_id, "channel_id": channel_id,
            "telegram_message_id": message_id, "status": status
        }, prefer="resolution=merge-duplicates,return=minimal")

    async def pending_posts(self):
        return await self.request("GET", "posts", params={
            "select": "*", "status": "eq.scheduled",
            "scheduled_at": "lte.now()", "order": "scheduled_at.asc", "limit": "20"
        })

    async def get_post_deliveries(self, post_id: int):
        return await self.request("GET", "post_deliveries", params={
            "select": "*,channels(*)", "post_id": f"eq.{post_id}"
        })

    async def save_snapshot(self, channel_id: int, count: int):
        await self.request("POST", "subscriber_snapshots", json={
            "channel_id": channel_id, "member_count": count
        }, prefer="return=minimal")

    async def close(self):
        await self.client.aclose()

db = Database()
