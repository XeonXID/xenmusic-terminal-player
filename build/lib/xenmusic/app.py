import asyncio

from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical

from textual.widgets import (
    Header,
    Footer,
    Static,
    DataTable,
    Button,
    Input,
    Select,
)

from .config import Settings
from .api import XenMusicAPI
from .player import AudioPlayer
from .screens import SetupScreen
from .widgets import Equalizer
from .actions import PlayerActions


class XenMusicApp(PlayerActions, App):
    TITLE = "XenMusic"
    SUB_TITLE = "MUSIC, IN YOUR TERMINAL"

    CSS = """
    Screen {
        background: #080808;
        color: #eeeeee;
    }

    Header {
        background: #101010;
        color: #ffffff;
    }

    Footer {
        background: #101010;
    }

    #shell {
        height: 1fr;
        padding: 0 1;
    }

    #sidebar {
        width: 23;
        min-width: 19;
        border: round #444444;
        padding: 1;
    }

    #main {
        width: 1fr;
        padding: 0 1;
    }

    #brand {
        height: 3;
        content-align: left middle;
        text-style: bold;
    }

    #tagline {
        height: 2;
        color: #888888;
    }

    .nav-label {
        height: 1;
        color: #888888;
        margin-top: 1;
    }

    .nav {
        width: 100%;
        height: 3;
        margin: 0;
        background: #101010;
        color: #dddddd;
        border: none;
    }

    .nav:focus {
        background: #eeeeee;
        color: #080808;
        text-style: bold;
    }

    #side-bottom {
        height: 1fr;
    }

    #connection {
        height: 3;
        color: #999999;
        border-top: solid #444444;
        padding-top: 1;
    }

    #welcome {
        height: 7;
        border: round #555555;
        padding: 1 2;
        margin-bottom: 1;
    }

    #welcome-title {
        text-style: bold;
    }

    #welcome-sub {
        color: #aaaaaa;
    }

    #section-head {
        height: 3;
        padding: 1 0;
        text-style: bold;
    }

    #section-note {
        height: 2;
        color: #888888;
    }

    #mobile-nav {
        display: none;
        width: 100%;
        height: 3;
        margin-bottom: 1;
    }

    #tracks {
        height: 1fr;
        border: round #444444;
    }

    DataTable > .datatable--header {
        background: #171717;
        color: #ffffff;
    }

    DataTable > .datatable--cursor {
        background: #eeeeee;
        color: #080808;
    }

    #player-dock {
        height: 9;
        border: round #777777;
        padding: 1;
        margin-top: 1;
    }

    #dock-top {
        height: 3;
    }

    #track-info {
        width: 1fr;
    }

    #track-title {
        text-style: bold;
    }

    #track-artist {
        color: #999999;
    }

    #equalizer {
        width: 1fr;
        height: 3;
        content-align: center middle;
        color: #eeeeee;
    }

    #progress-row {
        height: 1;
        color: #aaaaaa;
    }

    #controls {
        height: 3;
        align: center middle;
    }

    #controls Button {
        min-width: 9;
        height: 3;
        margin: 0 1;
        background: #171717;
        color: #eeeeee;
        border: solid #555555;
    }

    #controls Button:focus {
        background: #eeeeee;
        color: #080808;
    }

    #statusline {
        height: 1;
        color: #888888;
    }

    #searchbar {
        height: 3;
        display: none;
    }

    #searchbar Input {
        width: 1fr;
    }

    /* TABLET / TERMUX */
    @media (width < 90) {
        #sidebar {
            display: none;
        }

        #mobile-nav {
            display: block;
        }

        #main {
            padding: 0;
        }

        #welcome {
            height: 5;
            padding: 0 1;
        }

        #equalizer {
            display: none;
        }

        #player-dock {
            height: 8;
        }

        #controls Button {
            min-width: 7;
            margin: 0;
        }
    }

    /* SMALL PHONE TERMINAL */
    @media (width < 60) {
        Header {
            display: none;
        }

        Footer {
            display: none;
        }

        #welcome {
            display: none;
        }

        #section-head {
            height: 2;
            padding: 0;
        }

        #section-note {
            height: 1;
        }

        #player-dock {
            height: 6;
            padding: 0 1;
            margin-top: 0;
        }

        #dock-top {
            height: 2;
        }

        #progress-row {
            display: none;
        }

        #controls {
            height: 3;
        }

        #controls Button {
            min-width: 5;
            width: 1fr;
            padding: 0;
        }

        #statusline {
            display: none;
        }
    }

    /* SHORT TERMINAL */
    @media (height < 25) {
        #welcome {
            display: none;
        }

        #tagline {
            display: none;
        }

        .nav-label {
            display: none;
        }

        #player-dock {
            height: 6;
        }

        #equalizer {
            display: none;
        }

        #progress-row {
            display: none;
        }
    }
    """

    BINDINGS = [
        Binding("ctrl+k", "search", "Search"),
        Binding("/", "search", "Search"),
        Binding("h", "home", "Home"),
        Binding("t", "trending", "Trending"),
        Binding("p", "personal", "For You"),
        Binding("c", "continue_listening", "Continue"),
        Binding("l", "library", "Library"),
        Binding("f", "favorites", "Liked"),
        Binding("space", "toggle_pause", "Play/Pause"),
        Binding("n", "next_track", "Next"),
        Binding("s", "stop", "Stop"),
        Binding("e", "settings", "Settings"),
        Binding("r", "refresh", "Refresh"),
        Binding("q", "quit", "Quit"),
    ]

    def __init__(self):
        super().__init__()

        self.settings = Settings()
        self.api = XenMusicAPI(self.settings)

        self.player = AudioPlayer(
            self.settings.get("mpv_path") or "mpv"
        )

        self.tracks = []
        self.index = 0
        self.view = "Home"
        self.last_query = ""
        self.current_track = None
        self.paused = False

    def compose(self) -> ComposeResult:
        yield Header()

        with Horizontal(id="shell"):

            with Vertical(id="sidebar"):
                yield Static(
                    "X E N M U S I C",
                    id="brand"
                )

                yield Static(
                    "YOUR TERMINAL MUSIC PLAYER",
                    id="tagline"
                )

                yield Static(
                    "DISCOVER",
                    classes="nav-label"
                )

                yield Button(
                    "⌂  Home",
                    id="nav-home",
                    classes="nav"
                )

                yield Button(
                    "⌕  Search",
                    id="nav-search",
                    classes="nav"
                )

                yield Button(
                    "↗  Trending",
                    id="nav-trending",
                    classes="nav"
                )

                yield Button(
                    "✦  For You",
                    id="nav-personal",
                    classes="nav"
                )

                yield Static(
                    "YOUR LIBRARY",
                    classes="nav-label"
                )

                yield Button(
                    "♫  Continue listening",
                    id="nav-continue_listening",
                    classes="nav"
                )

                yield Button(
                    "♥  Liked songs",
                    id="nav-favorites",
                    classes="nav"
                )

                yield Button(
                    "◷  Listening history",
                    id="nav-history",
                    classes="nav"
                )

                yield Static("", id="side-bottom")

                yield Button(
                    "⚙  Settings",
                    id="nav-settings",
                    classes="nav"
                )

                yield Static(
                    "○  NOT CONNECTED",
                    id="connection"
                )

            with Vertical(id="main"):

                yield Select(
                    [
                        ("Home", "home"),
                        ("Search", "search"),
                        ("Trending", "trending"),
                        ("For You", "personal"),
                        ("Continue", "continue_listening"),
                        ("Liked songs", "favorites"),
                        ("History", "history"),
                        ("Settings", "settings"),
                    ],
                    value="home",
                    allow_blank=False,
                    id="mobile-nav"
                )

                with Vertical(id="welcome"):
                    yield Static(
                        "MUSIC, WITHOUT LEAVING YOUR TERMINAL",
                        id="welcome-title"
                    )

                    yield Static(
                        "Search your XenMusic catalog, explore recommendations, and play.",
                        id="welcome-sub"
                    )

                yield Static(
                    "HOME / MADE FOR YOU",
                    id="section-head"
                )

                yield Static(
                    "Pick something to listen to",
                    id="section-note"
                )

                yield DataTable(
                    id="tracks"
                )

                with Vertical(id="player-dock"):

                    with Horizontal(id="dock-top"):

                        with Vertical(id="track-info"):
                            yield Static(
                                "NOTHING PLAYING",
                                id="track-title"
                            )

                            yield Static(
                                "Choose a song to get started",
                                id="track-artist"
                            )

                        yield Equalizer()

                    yield Static(
                        "0:00 / 0:00",
                        id="progress-row"
                    )

                    with Horizontal(id="controls"):
                        yield Button(
                            "◀ Prev",
                            id="previous"
                        )

                        yield Button(
                            "▶ Play",
                            id="play",
                            variant="primary"
                        )

                        yield Button(
                            "Next ▶",
                            id="next"
                        )

                        yield Button(
                            "■ Stop",
                            id="stop"
                        )

                yield Static(
                    "Ready · Press / to search · Enter to play · Space to pause",
                    id="statusline"
                )

        yield Footer()

    async def on_mount(self):
        table = self.query_one(
            DataTable
        )

        table.add_columns(
            "TRACK / ARTIST",
            "DURATION"
        )

        table.cursor_type = "row"

        if self.settings.ready:
            await self.connect_api()
            await self.action_home()

        else:
            self.set_status(
                "Welcome · Configure your XenMusic API connection in Settings"
            )

            self.push_screen(
                SetupScreen(self.settings),
                self.setup_done
            )

    async def setup_done(self, saved):
        if saved:
            await self.connect_api()
            await self.action_home()

    async def connect_api(self):
        if not self.settings.ready:
            self.set_connection("○  API KEY REQUIRED")
            return

        try:
            await asyncio.to_thread(
                self.api.health
            )

            self.set_connection("●  CONNECTED")
            self.set_status("XenMusic API connected")

        except Exception as exc:
            self.set_connection("○  CONNECTION ERROR")
            self.set_status(str(exc))

    def set_connection(self, value):
        self.query_one(
            "#connection",
            Static
        ).update(value)

    def set_status(self, value):
        self.query_one(
            "#statusline",
            Static
        ).update(str(value)[:160])

    def set_section(self, title, note=""):
        self.view = title

        self.query_one(
            "#section-head",
            Static
        ).update(title.upper())

        self.query_one(
            "#section-note",
            Static
        ).update(note)

    async def load_tracks(self, title, method, *args):
        if not self.settings.ready:
            self.push_screen(
                SetupScreen(self.settings),
                self.setup_done
            )
            return

        self.set_section(
            title,
            "Loading your music..."
        )

        self.set_status(
            f"Loading {title.lower()}..."
        )

        try:
            payload = await asyncio.to_thread(
                method,
                *args
            )

            self.tracks = self.api.extract_tracks(payload)
            self.index = 0

            self.render_tracks()

            self.query_one(
                "#section-note",
                Static
            ).update(
                f"{len(self.tracks)} tracks · Enter to play"
            )

            self.set_status(
                f"{title} · {len(self.tracks)} tracks loaded"
            )

        except Exception as exc:
            self.tracks = []
            self.render_tracks()

            self.set_status(
                f"Could not load {title}: {exc}"
            )

            self.notify(
                str(exc),
                severity="error"
            )

    def render_tracks(self):
        table = self.query_one(
            DataTable
        )

        table.clear()

        for number, track in enumerate(
            self.tracks,
            1
        ):
            title = (
                track.get("title")
                or "Unknown title"
            )

            artist = self.api.artist(track)

            duration = self.api.duration_seconds(track)

            if duration:
                duration_text = self.format_time(duration)
            else:
                duration_text = (
                    track.get("duration") or "—"
                )

            table.add_row(
                f"{number:02d}. {title}  ·  {artist}",
                duration_text,
                key=str(number - 1)
            )

        if self.tracks:
            table.move_cursor(
                row=min(
                    self.index,
                    len(self.tracks) - 1
                )
            )

    def on_data_table_row_selected(self, event):
        if event.data_table.id == "tracks":
            self.index = event.cursor_row

            asyncio.create_task(
                self.play_selected()
            )

    def on_data_table_row_highlighted(self, event):
        if event.data_table.id == "tracks":
            self.index = event.cursor_row

    async def on_select_changed(self, event):
        if event.select.id != "mobile-nav":
            return

        handler = getattr(
            self,
            f"action_{event.value}",
            None
        )

        if handler:
            await handler()

    @staticmethod
    def format_time(seconds):
        return (
            f"{seconds // 60}:{seconds % 60:02d}"
            if seconds
            else "—"
        )

    async def on_unmount(self):
        await asyncio.to_thread(
            self.player.stop
        )

        self.api.close()


def main():
    XenMusicApp().run()