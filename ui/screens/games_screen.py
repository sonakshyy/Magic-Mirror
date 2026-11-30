"""
ui/screens/games_screen.py — Game zone screen.

Displays a menu of games and shows the current game interaction output.
"""
from __future__ import annotations
from PyQt5.QtWidgets import (
    QVBoxLayout, QHBoxLayout, QLabel, QSpacerItem, QSizePolicy, QFrame,
)
from PyQt5.QtCore import Qt, pyqtSlot
from PyQt5.QtGui import QFont

from core.config import FG_COLOR, ACCENT_COLOR
from core.event_bus import bus
from ui.screens.base_screen import BaseScreen

_GAMES = [
    ("never_have_i_ever",    "🙅  Never Have I Ever"),
    ("truth_or_dare",        "🎯  Truth or Dare"),
    ("diss_battle",          "🔥  Diss Battle"),
    ("antakshari",           "🎵  Antakshari"),
]


class GameMenuItem(QLabel):
    BASE  = "color: #888888; background: transparent; padding: 8px 0px;"
    FOCUS = "color: #FFFFFF; background: transparent; padding: 8px 0px;"

    def __init__(self, text: str, game_id: str):
        super().__init__(text)
        self.game_id = game_id
        font = QFont("Helvetica Neue", 20)
        self.setFont(font)
        self.setAlignment(Qt.AlignCenter)
        self.setStyleSheet(self.BASE)

    def set_active(self, active: bool):
        self.setStyleSheet(self.FOCUS if active else self.BASE)


class GamesScreen(BaseScreen):
    def __init__(self):
        super().__init__()
        self._items: list[GameMenuItem] = []
        self._active_game: str | None = None
        self._user_turn = False
        self._build_ui()
        bus.game_selected.connect(self._on_game_selected)
        bus.game_output.connect(self._on_game_output)
        bus.listening_started.connect(self._on_listening_started)
        bus.listening_stopped.connect(self._on_listening_stopped)
        bus.switch_screen.connect(self._on_switch_screen)

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(80, 60, 80, 60)
        root.setSpacing(0)

        # Header
        header = self.make_label("GAME ZONE", 13, color="#444444")
        root.addWidget(header)

        root.addSpacerItem(QSpacerItem(0, 20, QSizePolicy.Minimum, QSizePolicy.Fixed))

        title = self.make_label("Choose a Game", 38, bold=True)
        root.addWidget(title)

        root.addSpacerItem(QSpacerItem(0, 40, QSizePolicy.Minimum, QSizePolicy.Fixed))

        # Menu
        for gid, label in _GAMES:
            item = GameMenuItem(label, gid)
            self._items.append(item)
            root.addWidget(item)
            # separator
            sep = QFrame()
            sep.setFrameShape(QFrame.HLine)
            sep.setStyleSheet("color: #1A1A1A;")
            root.addWidget(sep)

        root.addSpacerItem(QSpacerItem(0, 30, QSizePolicy.Minimum, QSizePolicy.Fixed))

        # Game output area (appears when game is active)
        self._output_lbl = self.make_label("", 22, color="#CCCCCC")
        self._output_lbl.setWordWrap(True)
        self._output_lbl.setAlignment(Qt.AlignCenter)
        self._output_lbl.hide()
        root.addWidget(self._output_lbl)

        # Listening indicator (shown when waiting for user input in Antakshari)
        self._listening_lbl = self.make_label("🎤  Listening...", 16, color="#555555")
        self._listening_lbl.setAlignment(Qt.AlignCenter)
        self._listening_lbl.hide()
        root.addWidget(self._listening_lbl)

        root.addSpacerItem(QSpacerItem(0, 0, QSizePolicy.Minimum, QSizePolicy.Expanding))

        hint = self.make_label(
            "Say a game name or  「 go back 」  to exit", 13, color="#333333"
        )
        root.addWidget(hint)

        self.setLayout(root)

    @pyqtSlot(str)
    def _on_game_selected(self, game_id: str):
        self._active_game = game_id
        # "selector" means we're back at the choose-a-game screen — reset UI
        if game_id == "selector":
            for item in self._items:
                item.set_active(False)
            self._output_lbl.hide()
            self._listening_lbl.hide()
            return
        for item in self._items:
            item.set_active(item.game_id == game_id)
        self._output_lbl.setText("")
        self._output_lbl.show()
        self._listening_lbl.hide()

    @pyqtSlot(str)
    def _on_switch_screen(self, key: str):
        # When navigating TO games screen fresh (not via game_selected), reset UI
        if key == "games":
            self._user_turn = False
            self._listening_lbl.hide()

    @pyqtSlot(str)
    def _on_game_output(self, text: str):
        self._output_lbl.setText(text)
        # Show listening cue when it's user's turn in Antakshari
        if self._active_game == "antakshari" and "tumhari baari" in text.lower():
            self._user_turn = True
            self._listening_lbl.show()
        else:
            self._user_turn = False
            self._listening_lbl.hide()

    @pyqtSlot()
    def _on_listening_started(self):
        if self._active_game and self._user_turn:
            self._listening_lbl.setText("🎤  Listening...")
            self._listening_lbl.setStyleSheet("color: #00CC88;")

    @pyqtSlot()
    def _on_listening_stopped(self):
        if self._active_game and self._user_turn:
            self._listening_lbl.setText("💭  Processing...")
            self._listening_lbl.setStyleSheet("color: #888888;")
