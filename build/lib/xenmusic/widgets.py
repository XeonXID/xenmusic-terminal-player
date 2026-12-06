import math
import random

from textual.widgets import Static


class Equalizer(Static):
    BARS = "▁▂▃▄▅▆▇█"

    def __init__(self):
        super().__init__(
            "",
            id="equalizer"
        )

        self.active = False
        self.phase = 0

    def on_mount(self):
        self.set_interval(
            0.11,
            self.animate
        )

    def animate(self):
        if not self.active:
            self.update(
                "  " + " ".join("▁" for _ in range(14))
            )
            return

        self.phase += 1

        bars = []

        for index in range(14):
            wave = (
                math.sin(
                    self.phase * 0.48 + index * 0.73
                ) + 1
            ) / 2

            noise = random.random() * 0.3

            level = min(
                7,
                int((wave * 0.7 + noise) * 8)
            )

            bars.append(self.BARS[level])

        self.update("  " + " ".join(bars))