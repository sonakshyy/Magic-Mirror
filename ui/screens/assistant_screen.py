"""
ui/screens/assistant_screen.py — Minimal, modern assistant screen.

Layout (top → bottom):
  • Time strip (top-left) + weather (top-right)  — dim, ambient info
  • [large flex space]
  • State indicator — centered, displays real-time interaction state:
      "Listening..."  /  "Thinking..."  /  "Searching..."  /  "Answering..."
  • [small flex space]

Avatar removed completely.
Full response text removed — states only.
All bus signals preserved so the rest of the pipeline needs zero changes.
"""
from __future__ import annotations

from datetime import datetime

from PyQt5.QtWidgets import (
    QVBoxLayout, QHBoxLayout, QLabel,
    QSpacerItem, QSizePolicy,
)
from PyQt5.QtCore import Qt, QTimer, pyqtSlot
from PyQt5.QtGui import QFont

from core.config import FG_COLOR
from core.event_bus import bus
from ui.screens.base_screen import BaseScreen

# ── Visual constants ──────────────────────────────────────────────────────────
_TIME_COLOR    = "#2A2A2A"
_WEATHER_COLOR = "#2A2A2A"

_STATE_LABELS = {
    "LISTENING": "Listening...",
    "THINKING":  "Thinking...",
    "SEARCHING": "Searching...",
    "ANSWERING": "Answering...",
    "IDLE":      "",
}

_STATE_TEXT_COLORS = {
    "LISTENING": "#2ECC71",
    "THINKING":  "#3498DB",
    "SEARCHING": "#E67E22",
    "ANSWERING": "#9B59B6",
    "IDLE":      "#1A1A1A",
}


class AssistantScreen(BaseScreen):
    def __init__(self):
        super().__init__()
        self._current_name = "Mirror"
        self._build_ui()
        self._start_clock()
        self._wire_extra()

    # ── UI ────────────────────────────────────────────────────────────────────

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(50, 28, 50, 28)
        root.setSpacing(0)

        # ── Top bar: time (left) · weather (right) ────────────────────────────
        top = QHBoxLayout()
        self._time_lbl = self.make_label(
            "", 12, color=_TIME_COLOR, align=Qt.AlignLeft,
        )
        self._wthr_lbl = self.make_label(
            "", 11, color=_WEATHER_COLOR, align=Qt.AlignRight,
        )
        top.addWidget(self._time_lbl)
        top.addStretch()
        top.addWidget(self._wthr_lbl)
        root.addLayout(top)

        # ── Large flex space ──────────────────────────────────────────────────
        root.addSpacerItem(
            QSpacerItem(0, 0, QSizePolicy.Minimum, QSizePolicy.Expanding)
        )

        # ── State indicator — centered, large, glowing ────────────────────────
        self._state_lbl = QLabel("")
        state_font = QFont("Helvetica Neue", 28)
        state_font.setWeight(QFont.Light)
        state_font.setLetterSpacing(QFont.AbsoluteSpacing, 3.0)
        self._state_lbl.setFont(state_font)
        self._state_lbl.setAlignment(Qt.AlignHCenter | Qt.AlignVCenter)
        self._state_lbl.setWordWrap(False)
        self._state_lbl.setStyleSheet(
            f"color: {_STATE_TEXT_COLORS['LISTENING']}; background: transparent;"
        )
        self._state_lbl.setText(_STATE_LABELS["LISTENING"])

        state_row = QHBoxLayout()
        state_row.addStretch()
        state_row.addWidget(self._state_lbl)
        state_row.addStretch()
        root.addLayout(state_row)

        # ── Small flex space below ────────────────────────────────────────────
        root.addSpacerItem(
            QSpacerItem(0, 0, QSizePolicy.Minimum, QSizePolicy.Expanding)
        )

        self.setLayout(root)

    # ── Wiring ────────────────────────────────────────────────────────────────

    def _wire_extra(self):
        bus.assistant_activated.connect(self._on_activated)
        bus.assistant_deactivated.connect(self._on_deactivated)
        bus.tts_started.connect(self._on_tts_start)
        bus.tts_finished.connect(self._on_tts_finish)
        bus.response_ready.connect(self._on_response)
        bus.weather_updated.connect(self._on_weather)
        bus.mode_changed.connect(self._on_mode)
        bus.state_changed.connect(self._on_state_changed)

    # ── Clock ─────────────────────────────────────────────────────────────────

    def _start_clock(self):
        self._update_clock()
        self._clock = QTimer(self)
        self._clock.timeout.connect(self._update_clock)
        self._clock.start(1000)

    def _update_clock(self):
        now = datetime.now()
        self._time_lbl.setText(now.strftime("%I:%M %p"))

    # ── Slots ─────────────────────────────────────────────────────────────────

    @pyqtSlot(str)
    def _on_activated(self, name: str):
        self._current_name = name
        self._set_state_display("LISTENING")

    @pyqtSlot()
    def _on_deactivated(self):
        self._set_state_display("IDLE")

    @pyqtSlot()
    def _on_tts_start(self):
        self._set_state_display("ANSWERING")

    @pyqtSlot()
    def _on_tts_finish(self):
        self._set_state_display("LISTENING")

    @pyqtSlot(str, str)
    def _on_response(self, text: str, lang: str):
        # Intentionally blank — no raw text shown, state indicators only
        pass

    @pyqtSlot(dict)
    def _on_weather(self, data: dict):
        self._wthr_lbl.setText(
            f"{data.get('temp', '--')}°C  {data.get('description', '')}"
        )

    @pyqtSlot(str)
    def _on_mode(self, mode: str):
        pass  # state_changed signal handles real-time display

    @pyqtSlot(str)
    def _on_state_changed(self, state: str):
        self._set_state_display(state)

    # ── Helper ────────────────────────────────────────────────────────────────

    def _set_state_display(self, state: str):
        label = _STATE_LABELS.get(state, "")
        color = _STATE_TEXT_COLORS.get(state, "#1A1A1A")
        self._state_lbl.setText(label)
        self._state_lbl.setStyleSheet(
            f"color: {color}; background: transparent;"
        )
