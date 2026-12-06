
import json
from pathlib import Path
from platformdirs import user_config_dir


APP_NAME = "xenmusic-player"
APP_VERSION = "1.0.0"

DEFAULT_BASE_URL = "https://musicapi.xenstudio.my.id"


class Settings:
    def __init__(self):
        self.path = (
            Path(user_config_dir(APP_NAME))
            / "config.json"
        )

        self.data = {
            "version": APP_VERSION,
            "base_url": DEFAULT_BASE_URL,
            "api_key": "",

            # XenAuth OAuth credentials
            "xenauth_client_id": "",
            "xenauth_client_secret": "",
            "xenauth_scopes": (
                "music:recommendations:read music:history:read"
            ),

            # OAuth tokens
            "listener_token": "",
            "xenauth_refresh_token": "",
            "xenauth_token_type": "Bearer",

            "quality": "original",
            "mpv_path": "mpv",
        }

        self.load()

    def load(self):
        if not self.path.exists():
            return

        try:
            stored = json.loads(
                self.path.read_text(encoding="utf-8")
            )

            if isinstance(stored, dict):
                self.data.update(stored)

        except (OSError, ValueError):
            pass

        self.data["base_url"] = str(
            self.data.get("base_url") or DEFAULT_BASE_URL
        ).rstrip("/")

    def save(self):
        self.path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        self.path.write_text(
            json.dumps(self.data, indent=2),
            encoding="utf-8"
        )

        try:
            self.path.chmod(0o600)
        except OSError:
            pass

    def get(self, key):
        return self.data.get(key, "")

    def update(self, **values):
        self.data.update(values)

        self.data["base_url"] = str(
            self.data.get("base_url") or DEFAULT_BASE_URL
        ).rstrip("/")

        self.save()

    def clear_xenauth(self):
        self.update(
            listener_token="",
            xenauth_refresh_token="",
            xenauth_token_type="Bearer",
        )

    @property
    def ready(self):
        return bool(
            self.get("base_url")
            and self.get("api_key")
        )

    @property
    def has_xenauth_config(self):
        return bool(
            self.get("xenauth_client_id")
            and self.get("xenauth_client_secret")
        )

    @property
    def has_listener_token(self):
        return bool(self.get("listener_token"))

    @property
    def authenticated(self):
        return self.has_listener_token
