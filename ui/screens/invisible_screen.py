"""
ui/screens/invisible_screen.py — Completely black screen.
The mirror becomes invisible; say 'become visible' to return.
"""
from PyQt5.QtWidgets import QVBoxLayout
from PyQt5.QtCore import Qt
from ui.screens.base_screen import BaseScreen


class InvisibleScreen(BaseScreen):
    """Renders only black — the mirror appears off."""

    def __init__(self):
        super().__init__()
        # Override subtitle and dot visibility logic:
        # In invisible mode we really want nothing showing.
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self.setLayout(layout)

    # Suppress subtitle and listening dot while invisible
    def _on_show_subtitle(self, text: str):
        pass   # intentionally silent

    def _on_listening_started(self):
        pass

    def _on_listening_stopped(self):
        pass
