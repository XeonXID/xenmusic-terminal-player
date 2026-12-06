
import asyncio

from textual.containers import (
    Horizontal,
    Vertical,
    VerticalScroll,
)
from textual.screen import ModalScreen
from textual.widgets import (
    Input,
    Button,
    Static,
    Select,
    Label,
)

from .auth import XenAuth


class SetupScreen(ModalScreen):
    CSS = """
    SetupScreen {
        align: center middle;
    }

    #setup-box {
        width: 90%;
        max-width: 76;
        max-height: 92%;
        height: auto;
        padding: 1 2;
        border: round white;
        background: #101010;
    }

    #setup-scroll {
        height: auto;
        max-height: 1fr;
    }

    #setup-box Input {
        margin-bottom: 1;
    }

    #setup-actions {
        height: 3;
        align-horizontal: right;
    }

    .hint {
        color: #999999;
        height: auto;
        margin-top: 1;
    }
    """

    def __init__(self, settings):
        super().__init__()
        self.settings = settings
        self.connecting = False

    def compose(self):
        with Vertical(id="setup-box"):
            yield Static("XENMUSIC / SETTINGS")

            with VerticalScroll(id="setup-scroll"):
                yield Label("API base URL")

                yield Input(
                    self.settings.get("base_url"),
                    id="base_url"
                )

                yield Label("Developer API Key · X-API-Key")

                yield Input(
                    self.settings.get("api_key"),
                    password=True,
                    id="api_key"
                )

                yield Static("XENAUTH / PERSONAL FEATURES")

                yield Label("XenAuth Client ID")

                yield Input(
                    self.settings.get("xenauth_client_id"),
                    id="xenauth_client_id"
                )

                yield Label("XenAuth Client Secret")

                yield Input(
                    self.settings.get("xenauth_client_secret"),
                    password=True,
                    id="xenauth_client_secret"
                )

                yield Label("OAuth Scopes")

                yield Input(
                    self.settings.get("xenauth_scopes"),
                    id="xenauth_scopes"
                )

                yield Static(
                    "Isi Client ID dan Client Secret dari XenAuth. "
                    "Redirect URI OAuth harus "
                    "http://127.0.0.1:8765/callback",
                    classes="hint"
                )

                yield Static(
                    (
                        "XenAuth: CONNECTED"
                        if self.settings.authenticated
                        else "XenAuth: NOT CONNECTED"
                    ),
                    id="xenauth-status"
                )

                yield Label("Audio quality")

                yield Select(
                    [
                        ("Original", "original"),
                        ("High quality", "hq"),
                        ("Upscale", "upscale"),
                    ],
                    value=self.settings.get("quality") or "original",
                    id="quality"
                )

                yield Label("MPV executable")

                yield Input(
                    self.settings.get("mpv_path") or "mpv",
                    id="mpv_path"
                )

                yield Static(
                    "API Key digunakan untuk Search, Trending, dan Stream. "
                    "XenAuth digunakan untuk fitur personal.",
                    classes="hint"
                )

            with Horizontal(id="setup-actions"):
                yield Button("Cancel", id="cancel")
                yield Button("Save", id="save")
                yield Button(
                    "Connect XenAuth",
                    id="connect",
                    variant="primary"
                )

    def save_settings(self):
        base_url = self.query_one("#base_url", Input).value.strip()
        api_key = self.query_one("#api_key", Input).value.strip()

        if not base_url.startswith(("http://", "https://")):
            raise ValueError(
                "API Base URL harus menggunakan HTTP atau HTTPS."
            )

        if not api_key:
            raise ValueError("Developer API Key wajib diisi.")

        self.settings.update(
            base_url=base_url,
            api_key=api_key,
            xenauth_client_id=self.query_one(
                "#xenauth_client_id", Input
            ).value.strip(),
            xenauth_client_secret=self.query_one(
                "#xenauth_client_secret", Input
            ).value.strip(),
            xenauth_scopes=self.query_one(
                "#xenauth_scopes", Input
            ).value.strip(),
            quality=self.query_one(
                "#quality", Select
            ).value,
            mpv_path=self.query_one(
                "#mpv_path", Input
            ).value.strip() or "mpv"
        )

    async def on_button_pressed(self, event):
        action = event.button.id

        if action == "cancel":
            self.dismiss(False)
            return

        if self.connecting:
            return

        try:
            self.save_settings()
        except ValueError as exc:
            self.notify(str(exc), severity="error")
            return

        if action == "save":
            self.dismiss(True)
            return

        if action == "connect":
            if not self.settings.has_xenauth_config:
                self.notify(
                    "Isi XenAuth Client ID dan Client Secret.",
                    severity="warning"
                )
                return

            self.connecting = True
            event.button.disabled = True
            event.button.label = "Connecting..."

            try:
                user = await asyncio.to_thread(
                    XenAuth(self.settings).login
                )

                self.notify(
                    "XenAuth berhasil terhubung.",
                    severity="information"
                )

                self.dismiss(True)

            except Exception as exc:
                self.notify(
                    f"XenAuth login gagal: {exc}",
                    severity="error"
                )

                event.button.disabled = False
                event.button.label = "Connect XenAuth"

            finally:
                self.connecting = False


class SearchScreen(ModalScreen):
    CSS = """
    SearchScreen {
        align: center middle;
    }

    #search-box {
        width: 85%;
        max-width: 64;
        height: auto;
        padding: 1 2;
        border: round white;
        background: #101010;
    }

    #search-box Input {
        margin: 1 0;
    }

    #search-actions {
        height: 3;
        align-horizontal: right;
    }
    """

    def compose(self):
        with Vertical(id="search-box"):
            yield Static("SEARCH XENMUSIC")

            yield Input(
                placeholder="Song, artist, album...",
                id="query"
            )

            with Horizontal(id="search-actions"):
                yield Button("Cancel", id="cancel")
                yield Button(
                    "Search",
                    id="search",
                    variant="primary"
                )

    def on_button_pressed(self, event):
        if event.button.id == "search":
            query = self.query_one(
                "#query", Input
            ).value.strip()

            self.dismiss(query)
        else:
            self.dismiss(None)

    def on_input_submitted(self, event):
        if event.input.id == "query":
            self.dismiss(event.value.strip())
