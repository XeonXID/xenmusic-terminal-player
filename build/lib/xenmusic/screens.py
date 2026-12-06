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

                yield Label(
                    "XenAuth listener access token · optional"
                )

                yield Input(
                    self.settings.get("listener_token"),
                    password=True,
                    id="listener_token"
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
                    "Developer API Key digunakan untuk akses API. "
                    "XenAuth Access Token digunakan untuk fitur personal. "
                    "Keduanya berbeda.",
                    classes="hint"
                )

            with Horizontal(id="setup-actions"):
                yield Button(
                    "Cancel",
                    id="cancel"
                )

                yield Button(
                    "Save settings",
                    id="save",
                    variant="primary"
                )

    def on_button_pressed(self, event):
        if event.button.id == "cancel":
            self.dismiss(False)
            return

        base_url = self.query_one(
            "#base_url",
            Input
        ).value.strip()

        api_key = self.query_one(
            "#api_key",
            Input
        ).value.strip()

        if not base_url.startswith(("http://", "https://")):
            self.notify(
                "API Base URL harus menggunakan HTTP atau HTTPS.",
                severity="error"
            )
            return

        if not api_key:
            self.notify(
                "Developer API Key wajib diisi.",
                severity="error"
            )
            return

        self.settings.update(
            base_url=base_url,
            api_key=api_key,
            listener_token=self.query_one(
                "#listener_token",
                Input
            ).value.strip(),
            quality=self.query_one(
                "#quality",
                Select
            ).value,
            mpv_path=self.query_one(
                "#mpv_path",
                Input
            ).value.strip() or "mpv"
        )

        self.dismiss(True)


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
                yield Button(
                    "Cancel",
                    id="cancel"
                )

                yield Button(
                    "Search",
                    id="search",
                    variant="primary"
                )

    def on_button_pressed(self, event):
        if event.button.id == "search":
            query = self.query_one(
                "#query",
                Input
            ).value.strip()

            self.dismiss(query)
        else:
            self.dismiss(None)

    def on_input_submitted(self, event):
        if event.input.id == "query":
            self.dismiss(
                event.value.strip()
            )