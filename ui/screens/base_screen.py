"""
ui/screens/base_screen.py — Base class for all mirror screens.

Provides:
  • Black background, white text, common font helpers.
  • A subtitle label wired to bus.show_subtitle / bus.clear_subtitle.
  • A listening-indicator dot that pulses while STT is active.
"""
from PyQt5.QtWidgets import QWidget, QLabel, QVBoxLayout
from PyQt5.QtCore import Qt, QPropertyAnimation, QEasingCurve, pyqtSlot
from PyQt5.QtGui import QFont, QColor, QPalette

from core.config import BG_COLOR, FG_COLOR, ACCENT_COLOR, FONT_FAMILY
from core.event_bus import bus


def _make_label(
    text: str = "",
    size: int = 18,
    bold: bool = False,
    color: str = FG_COLOR,
    align=Qt.AlignCenter,
) -> QLabel:
    lbl = QLabel(text)
    font = QFont(FONT_FAMILY, size)
    font.setBold(bold)
    lbl.setFont(font)
    lbl.setStyleSheet(f"color: {color}; background: transparent;")
    lbl.setAlignment(align)
    lbl.setWordWrap(True)
    return lbl


class BaseScreen(QWidget):
    """All screens inherit from this."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setStyleSheet(f"background-color: {BG_COLOR};")
        self._setup_subtitle()
        self._setup_listening_dot()
        self._wire_bus()

    # ── Subtitle overlay ──────────────────────────────────────────────────────

    def _setup_subtitle(self):
        self._subtitle = QLabel("", self)
        font = QFont(FONT_FAMILY, 16)
        font.setItalic(True)
        self._subtitle.setFont(font)
        self._subtitle.setStyleSheet(
            f"color: {ACCENT_COLOR}; background: transparent;"
        )
        self._subtitle.setAlignment(Qt.AlignCenter)
        self._subtitle.setWordWrap(True)
        # Position at bottom — updated in resizeEvent
        self._subtitle.hide()

    def _setup_listening_dot(self):
        """Small pulsing dot in top-right corner while listening."""
        self._dot = QLabel("●", self)
        self._dot.setStyleSheet("color: #FF3333; background: transparent;")
        self._dot.setFont(QFont(FONT_FAMILY, 14))
        self._dot.setFixedSize(24, 24)
        self._dot.hide()

        self._dot_anim = QPropertyAnimation(self._dot, b"windowOpacity")
        self._dot_anim.setDuration(800)
        self._dot_anim.setStartValue(1.0)
        self._dot_anim.setEndValue(0.2)
        self._dot_anim.setEasingCurve(QEasingCurve.InOutSine)
        self._dot_anim.setLoopCount(-1)   # infinite

    def _wire_bus(self):
        bus.show_subtitle.connect(self._on_show_subtitle)
        bus.clear_subtitle.connect(self._on_clear_subtitle)
        bus.listening_started.connect(self._on_listening_started)
        bus.listening_stopped.connect(self._on_listening_stopped)

    # ── Slots ─────────────────────────────────────────────────────────────────

    @pyqtSlot(str)
    def _on_show_subtitle(self, text: str):
        if not self.isVisible():
            return
        self._subtitle.setText(text)
        self._subtitle.show()
        self._reposition_subtitle()

    @pyqtSlot()
    def _on_clear_subtitle(self):
        self._subtitle.hide()
        self._subtitle.setText("")

    @pyqtSlot()
    def _on_listening_started(self):
        if not self.isVisible():
            return
        self._dot.show()
        self._dot_anim.start()

    @pyqtSlot()
    def _on_listening_stopped(self):
        self._dot_anim.stop()
        self._dot.hide()

    # ── Layout helpers ────────────────────────────────────────────────────────

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._reposition_subtitle()
        # Dot: top-right
        self._dot.move(self.width() - 34, 10)

    def _reposition_subtitle(self):
        margin = 40
        h = 100
        self._subtitle.setGeometry(
            margin,
            self.height() - h - margin,
            self.width() - 2 * margin,
            h,
        )

    # ── Convenience factory ───────────────────────────────────────────────────

    @staticmethod
    def make_label(text="", size=18, bold=False, color=FG_COLOR, align=Qt.AlignCenter):
        return _make_label(text, size, bold, color, align)
