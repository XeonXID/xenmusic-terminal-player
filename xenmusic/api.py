
from urllib.parse import quote

import httpx


class XenMusicAPI:
    MAX_LIMIT = 25
    DEFAULT_LIMIT = 20

    def __init__(self, settings):
        self.settings = settings

        self.client = httpx.Client(
            timeout=httpx.Timeout(
                timeout=60.0,
                connect=30.0,
                read=60.0,
                write=60.0,
                pool=30.0,
            ),
            follow_redirects=True,
        )

    def close(self):
        self.client.close()

    @staticmethod
    def normalize_limit(limit, default=DEFAULT_LIMIT):
        try:
            limit = int(limit)
        except (TypeError, ValueError):
            limit = default

        return max(1, min(limit, XenMusicAPI.MAX_LIMIT))

    def headers(self, personal=False):
        headers = {
            "X-API-Key": self.settings.get("api_key"),
            "Accept": "application/json",
            "User-Agent": "XenMusic-Terminal/1.0.0",
        }

        token = self.settings.get("listener_token")

        if personal and token:
            headers["Authorization"] = f"Bearer {token}"

        return headers

    def request(
        self,
        method,
        path,
        *,
        params=None,
        json=None,
        personal=False,
    ):
        if personal and not self.settings.authenticated:
            raise RuntimeError(
                "Login XenAuth diperlukan. Buka Settings "
                "dan tekan Connect XenAuth."
            )

        url = self.settings.get("base_url").rstrip("/") + path

        response = self.client.request(
            method,
            url,
            headers=self.headers(personal),
            params=params,
            json=json,
        )

        if response.is_error:
            try:
                detail = response.json()
            except ValueError:
                detail = response.text[:300]

            raise RuntimeError(
                f"HTTP {response.status_code}: {detail}"
            )

        content_type = response.headers.get(
            "content-type",
            "",
        )

        if "application/json" in content_type:
            return response.json()

        return response

    def health(self):
        return self.request("GET", "/api/health")

    def account(self):
        return self.request("GET", "/api/me")

    def search(self, query, limit=30):
        return self.request(
            "GET",
            "/api/search",
            params={
                "q": query,
                "limit": self.normalize_limit(limit),
            },
        )

    def trending(self, limit=30):
        return self.request(
            "GET",
            "/api/recommendations/trending",
            params={
                "limit": self.normalize_limit(limit),
            },
        )

    def personal(self, limit=30):
        return self.request(
            "GET",
            "/api/recommendations/personal",
            params={
                "limit": self.normalize_limit(limit),
            },
            personal=True,
        )

    def continue_listening(self, limit=30):
        return self.request(
            "GET",
            "/api/recommendations/continue",
            params={
                "limit": self.normalize_limit(limit),
            },
            personal=True,
        )

    def favorites(self, limit=50):
        return self.request(
            "GET",
            "/api/user/favorites",
            params={
                "limit": self.normalize_limit(limit),
            },
            personal=True,
        )

    def history(self, limit=50):
        return self.request(
            "GET",
            "/api/user/listening-history",
            params={
                "limit": self.normalize_limit(limit),
            },
            personal=True,
        )

    def report_event(
        self,
        track,
        event_type,
        position=0,
    ):
        payload = {
            "video_id": track.get("video_id", ""),
            "event_type": event_type,
            "title": track.get("title", ""),
            "artist": self.artist(track),
            "album": track.get("album", ""),
            "duration_seconds": self.duration_seconds(track),
            "position_seconds": max(0, int(position)),
            "metadata": {
                "source": "xenmusic-terminal",
            },
        }

        return self.request(
            "POST",
            "/api/listening/events",
            json=payload,
            personal=True,
        )

    def stream_url(self, video_id):
        quality = self.settings.get("quality") or "original"

        if quality not in ("original", "hq", "upscale"):
            quality = "original"

        encoded_id = quote(str(video_id), safe="")

        return (
            f"{self.settings.get('base_url').rstrip('/')}"
            f"/api/stream/{encoded_id}"
            f"?quality={quality}"
        )

    @staticmethod
    def extract_tracks(payload):
        if isinstance(payload, list):
            return payload

        if not isinstance(payload, dict):
            return []

        for key in ("results", "data", "tracks", "items"):
            value = payload.get(key)

            if isinstance(value, list):
                return value

            if isinstance(value, dict):
                for nested in (
                    "results",
                    "data",
                    "tracks",
                    "items",
                ):
                    nested_value = value.get(nested)

                    if isinstance(nested_value, list):
                        return nested_value

        return []

    @staticmethod
    def artist(track):
        artists = track.get("artists")

        if isinstance(artists, list):
            return ", ".join(str(item) for item in artists)

        return (
            track.get("artist")
            or track.get("author")
            or "Unknown artist"
        )

    @staticmethod
    def duration_seconds(track):
        value = (
            track.get("length_seconds")
            or track.get("duration_seconds")
        )

        if isinstance(value, (int, float)):
            return int(value)

        duration = track.get("duration", "")

        try:
            total = 0

            for part in str(duration).split(":"):
                total = total * 60 + int(part)

            return total

        except (TypeError, ValueError):
            return 0
