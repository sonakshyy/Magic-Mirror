"""
ui/screens/idle_screen.py — Clock, date, weather. Shown when no assistant is active.
"""
from PyQt5.QtWidgets import QVBoxLayout, QHBoxLayout, QSpacerItem, QSizePolicy, QLabel
from PyQt5.QtCore import Qt, QTimer
from datetime import datetime

from core.config import ACCENT_COLOR, FG_COLOR
from core.event_bus import bus
from ui.screens.base_screen import BaseScreen


class IdleScreen(BaseScreen):
    def __init__(self):
        super().__init__()
        self._weather: dict = {}
        self._build_ui()
        self._start_clock()
        bus.weather_updated.connect(self._on_weather)

    # ── UI construction ───────────────────────────────────────────────────────

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(60, 60, 60, 60)
        root.setSpacing(0)

        root.addSpacerItem(QSpacerItem(0, 0, QSizePolicy.Minimum, QSizePolicy.Expanding))

        # Time
        self._time_label = self.make_label("", 96, bold=True, color=FG_COLOR)
        root.addWidget(self._time_label)

        # Date
        self._date_label = self.make_label("", 22, color=ACCENT_COLOR)
        root.addWidget(self._date_label)

        root.addSpacerItem(QSpacerItem(0, 32, QSizePolicy.Minimum, QSizePolicy.Fixed))

        # Weather row
        self._weather_label = self.make_label("", 18, color=ACCENT_COLOR)
        root.addWidget(self._weather_label)

        root.addSpacerItem(QSpacerItem(0, 0, QSizePolicy.Minimum, QSizePolicy.Expanding))

        # Prompt at bottom
        prompt = self.make_label(
            "Say  「 Hello Smarty 」  or  「 Hello Sweety 」  to begin",
            15,
            color="#444444",
        )
        root.addWidget(prompt)

        self.setLayout(root)

    # ── Clock ─────────────────────────────────────────────────────────────────

    def _start_clock(self):
        self._update_clock()
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._update_clock)
        self._timer.start(1000)

    def _update_clock(self):
        now = datetime.now()
        self._time_label.setText(now.strftime("%I:%M"))
        self._date_label.setText(now.strftime("%A,  %B %d  %Y"))

    # ── Weather ───────────────────────────────────────────────────────────────

    def _on_weather(self, data: dict):
        self._weather = data
        desc = data.get("description", "")
        temp = data.get("temp", "--")
        city = data.get("city", "")
        hum  = data.get("humidity", "--")
        self._weather_label.setText(
            f"{city}  ·  {temp}°C  ·  {desc}  ·  Humidity {hum}%"
        )
