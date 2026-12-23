import os
from dataclasses import dataclass
from dotenv import load_dotenv

load_dotenv()

@dataclass(frozen=True)
class Settings:
    bot_token: str = os.getenv("BOT_TOKEN", "")
    admin_ids: tuple[int, ...] = tuple(
        int(x.strip()) for x in os.getenv("ADMIN_IDS", "").split(",") if x.strip()
    )
    supabase_url: str = os.getenv("SUPABASE_URL", "").rstrip("/")
    supabase_key: str = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "")
    webhook_base_url: str = os.getenv("WEBHOOK_BASE_URL", "").rstrip("/")
    webhook_path: str = os.getenv("WEBHOOK_PATH", "/telegram/webhook")
    webhook_secret: str = os.getenv("WEBHOOK_SECRET", "")
    port: int = int(os.getenv("PORT", "10000"))
    timezone: str = os.getenv("TIMEZONE", "Asia/Dushanbe")
    snapshot_interval_minutes: int = int(os.getenv("SNAPSHOT_INTERVAL_MINUTES", "60"))

    def validate(self) -> None:
        missing = [name for name, value in {
            "BOT_TOKEN": self.bot_token,
            "ADMIN_IDS": self.admin_ids,
            "SUPABASE_URL": self.supabase_url,
            "SUPABASE_SERVICE_ROLE_KEY": self.supabase_key,
        }.items() if not value]
        if missing:
            raise RuntimeError("Missing environment variables: " + ", ".join(missing))

settings = Settings()
