import json
from pathlib import Path

from platformdirs import user_config_dir


APP_NAME = "xenmusic-player"

DEFAULT_BASE_URL = "https://musicapi.xenstudio.my.id"


class Settings:
    def __init__(self):
        self.path = (
            Path(user_config_dir(APP_NAME))
            / "config.json"
        )

        self.data = {
            "base_url": DEFAULT_BASE_URL,
            "api_key": "",
            "listener_token": "",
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

    @property
    def ready(self):
        return bool(
            self.get("base_url")
            and self.get("api_key")
        )

    @property
    def has_listener_token(self):
        return bool(self.get("listener_token"))