import asyncio

from textual.widgets import (
    DataTable,
    Static,
    Input,
    Button,
)

from .screens import SetupScreen, SearchScreen


class PlayerActions:
    async def action_home(self):
        await self.load_tracks(
            "Home",
            self.api.trending
        )

    async def action_library(self):
        await self.action_history()

    async def action_search(self):
        self.push_screen(
            SearchScreen(),
            self.search_done
        )

    async def search_done(self, query):
        if query:
            self.last_query = query

            await self.load_tracks(
                f"Search · {query}",
                self.api.search,
                query
            )

    async def action_trending(self):
        await self.load_tracks(
            "Trending",
            self.api.trending
        )

    async def action_personal(self):
        if not self.settings.has_listener_token:
            self.notify(
                "Tambahkan XenAuth Access Token di Settings.",
                severity="warning"
            )
            return

        await self.load_tracks(
            "For You",
            self.api.personal
        )

    async def action_continue_listening(self):
        await self.load_tracks(
            "Continue listening",
            self.api.continue_listening
        )

    async def action_favorites(self):
        await self.load_tracks(
            "Liked songs",
            self.api.favorites
        )

    async def action_history(self):
        await self.load_tracks(
            "Listening history",
            self.api.history
        )

    async def action_settings(self):
        self.push_screen(
            SetupScreen(self.settings),
            self.setup_done
        )

    async def action_refresh(self):
        if self.view == "Trending":
            await self.action_trending()

        elif self.view == "For You":
            await self.action_personal()

        elif self.view == "Continue listening":
            await self.action_continue_listening()

        elif self.view == "Liked songs":
            await self.action_favorites()

        elif self.view == "Listening history":
            await self.action_history()

        elif self.view.startswith("Search"):
            if self.last_query:
                await self.search_done(self.last_query)

        else:
            await self.action_home()

    def selected_track(self):
        table = self.query_one(DataTable)

        row = table.cursor_row

        if 0 <= row < len(self.tracks):
            self.index = row
            return self.tracks[row]

        if self.tracks and 0 <= self.index < len(self.tracks):
            return self.tracks[self.index]

        return None

    async def action_play(self):
        await self.play_selected()

    async def play_selected(self):
        track = self.selected_track()

        if not track:
            self.notify(
                "Pilih lagu terlebih dahulu."
            )
            return

        video_id = track.get("video_id")

        if not video_id:
            self.notify(
                "Lagu ini tidak memiliki video_id.",
                severity="error"
            )
            return

        try:
            self.player.executable = (
                self.settings.get("mpv_path") or "mpv"
            )

            url = self.api.stream_url(video_id)

            await asyncio.to_thread(
                self.player.play,
                url,
                track.get("title", ""),
                self.api.headers(personal=False)
            )

            self.current_track = track
            self.paused = False

            self.query_one(
                "#track-title",
                Static
            ).update(
                track.get("title") or "Unknown title"
            )

            self.query_one(
                "#track-artist",
                Static
            ).update(
                self.api.artist(track)
            )

            self.query_one(
                "#play",
                Button
            ).label = "Ⅱ Pause"

            self.query_one("#equalizer").active = True

            self.set_status(
                f"Now playing · {track.get('title', 'Unknown title')}"
            )

            if self.settings.has_listener_token:
                asyncio.create_task(
                    self.report_play(track)
                )

        except Exception as exc:
            self.set_status(
                f"Playback error: {exc}"
            )

            self.notify(
                str(exc),
                severity="error"
            )

    async def report_play(self, track):
        try:
            await asyncio.to_thread(
                self.api.report_event,
                track,
                "play"
            )

        except Exception as exc:
            self.set_status(
                f"Playback started · history sync failed: {exc}"
            )

    async def action_stop(self):
        await asyncio.to_thread(
            self.player.stop
        )

        self.query_one(
            "#equalizer"
        ).active = False

        self.query_one(
            "#track-title",
            Static
        ).update("NOTHING PLAYING")

        self.query_one(
            "#track-artist",
            Static
        ).update("Choose a song to get started")

        self.query_one(
            "#play",
            Button
        ).label = "▶ Play"

        self.set_status("Playback stopped")

    async def action_toggle_pause(self):
        if not self.player.playing:
            await self.play_selected()
            return

        try:
            paused = await asyncio.to_thread(
                self.player.toggle_pause
            )

            self.paused = paused

            self.query_one(
                "#play",
                Button
            ).label = (
                "▶ Resume" if paused else "Ⅱ Pause"
            )

            self.set_status(
                "Paused" if paused else "Playing"
            )

        except Exception as exc:
            self.notify(
                str(exc),
                severity="warning"
            )

    async def action_next_track(self):
        if not self.tracks:
            return

        self.index = (
            self.index + 1
        ) % len(self.tracks)

        self.query_one(
            DataTable
        ).move_cursor(row=self.index)

        await self.play_selected()

    async def action_previous_track(self):
        if not self.tracks:
            return

        self.index = (
            self.index - 1
        ) % len(self.tracks)

        self.query_one(
            DataTable
        ).move_cursor(row=self.index)

        await self.play_selected()

    async def on_button_pressed(self, event):
        action = event.button.id or ""

        if action.startswith("nav-"):
            name = action[4:]

            handler = getattr(
                self,
                f"action_{name}",
                None
            )

            if handler:
                await handler()

        elif action == "play":
            await self.action_toggle_pause()

        elif action == "stop":
            await self.action_stop()

        elif action == "next":
            await self.action_next_track()

        elif action == "previous":
            await self.action_previous_track()

        elif action == "quick-search-submit":
            query = self.query_one(
                "#quick-search",
                Input
            ).value.strip()

            await self.search_done(query)