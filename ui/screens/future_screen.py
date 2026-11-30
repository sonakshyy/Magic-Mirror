"""
ui/screens/future_screen.py — Sheesha ki Nazar — Future Reading screen.

New flow:
  1. Ask birthdate  → show "🎂 Apna janam din batao…"
  2. Ask colour     → show "🎨 Apna favourite color batao…"
  3. Show reading   → scroll the result text
"""
from __future__ import annotations

from PyQt5.QtWidgets import (
    QVBoxLayout, QHBoxLayout, QLabel, QSpacerItem, QSizePolicy, QFrame,
    QScrollArea, QWidget,
)
from PyQt5.QtCore import Qt, QPropertyAnimation, QEasingCurve, pyqtSlot, QTimer
from PyQt5.QtGui import QFont

from core.config import FG_COLOR, ACCENT_COLOR
from core.event_bus import bus
from ui.screens.base_screen import BaseScreen


# ── Pulsing orb ───────────────────────────────────────────────────────────────
class _Orb(QLabel):
    def __init__(self):
        super().__init__("◉")
        self.setAlignment(Qt.AlignCenter)
        self.setFont(QFont("Helvetica Neue", 72))
        self.setStyleSheet("color: #FFFFFF; background: transparent;")

        self._anim = QPropertyAnimation(self, b"windowOpacity")
        self._anim.setDuration(1600)
        self._anim.setStartValue(1.0)
        self._anim.setEndValue(0.12)
        self._anim.setEasingCurve(QEasingCurve.InOutSine)
        self._anim.setLoopCount(-1)
        self._anim.start()

    def start_pulse(self):
        self._anim.start()
        self.setWindowOpacity(1.0)

    def stop_pulse(self):
        self._anim.stop()
        self.setWindowOpacity(1.0)


# ── Step indicator pill ───────────────────────────────────────────────────────
class _StepPill(QLabel):
    _ACTIVE   = "color: #FFFFFF; background: #222222; border: 1px solid #555555; border-radius: 14px; padding: 6px 18px;"
    _DONE     = "color: #00CC88; background: transparent; border: 1px solid #00CC88; border-radius: 14px; padding: 6px 18px;"
    _INACTIVE = "color: #444444; background: transparent; border: 1px solid #2A2A2A; border-radius: 14px; padding: 6px 18px;"

    def __init__(self, text: str):
        super().__init__(text)
        self.setAlignment(Qt.AlignCenter)
        self.setFont(QFont("Helvetica Neue", 13))
        self.set_inactive()

    def set_active(self):   self.setStyleSheet(self._ACTIVE)
    def set_done(self):     self.setStyleSheet(self._DONE)
    def set_inactive(self): self.setStyleSheet(self._INACTIVE)


# ═════════════════════════════════════════════════════════════════════════════
#  FutureScreen
# ═════════════════════════════════════════════════════════════════════════════
class FutureScreen(BaseScreen):
    def __init__(self):
        super().__init__()
        self._build_ui()
        self._wire()

    # ── Build ─────────────────────────────────────────────────────────────────
    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(60, 44, 60, 44)
        root.setSpacing(0)

        # ── Title ─────────────────────────────────────────────────────────────
        title = QLabel("SHEESHA  KI  NAZAR")
        title.setAlignment(Qt.AlignCenter)
        f = QFont("Helvetica Neue", 26, QFont.Light)
        f.setLetterSpacing(QFont.AbsoluteSpacing, 8)
        title.setFont(f)
        title.setStyleSheet("color: #FFFFFF; background: transparent;")
        root.addWidget(title)

        sub = QLabel("future reading  ·  mirror compliment")
        sub.setAlignment(Qt.AlignCenter)
        sub.setFont(QFont("Helvetica Neue", 11))
        sub.setStyleSheet("color: #444444; background: transparent; margin-bottom: 4px;")
        root.addWidget(sub)

        line = QFrame()
        line.setFrameShape(QFrame.HLine)
        line.setStyleSheet("color: #222222;")
        root.addWidget(line)

        root.addSpacerItem(QSpacerItem(0, 0, QSizePolicy.Minimum, QSizePolicy.Expanding))

        # ── Orb ───────────────────────────────────────────────────────────────
        orb_row = QHBoxLayout()
        orb_row.addStretch()
        self._orb = _Orb()
        orb_row.addWidget(self._orb)
        orb_row.addStretch()
        root.addLayout(orb_row)

        root.addSpacerItem(QSpacerItem(0, 24, QSizePolicy.Minimum, QSizePolicy.Fixed))

        # ── Step pills ────────────────────────────────────────────────────────
        pills_row = QHBoxLayout()
        pills_row.setSpacing(12)
        pills_row.addStretch()
        self._pill_birth = _StepPill("🎂  Birthdate")
        self._pill_color = _StepPill("🎨  Color")
        self._pill_done  = _StepPill("🔮  Reading")
        for p in (self._pill_birth, self._pill_color, self._pill_done):
            pills_row.addWidget(p)
        pills_row.addStretch()
        root.addLayout(pills_row)

        root.addSpacerItem(QSpacerItem(0, 20, QSizePolicy.Minimum, QSizePolicy.Fixed))

        # ── Instruction / result label ─────────────────────────────────────
        self._instruction = self.make_label(
            "Sheesha awaits…", 19, color=ACCENT_COLOR
        )
        self._instruction.setWordWrap(True)
        self._instruction.setAlignment(Qt.AlignCenter)
        root.addWidget(self._instruction)

        root.addSpacerItem(QSpacerItem(0, 0, QSizePolicy.Minimum, QSizePolicy.Expanding))

        # ── Hint ──────────────────────────────────────────────────────────────
        hint = self.make_label(
            "Bol ke jawab do  ·  「 exit 」 to go back", 12, color="#333333"
        )
        root.addWidget(hint)

        self.setLayout(root)

    # ── Wire signals ─────────────────────────────────────────────────────────
    def _wire(self):
        bus.future_step_update.connect(self._on_step_update)
        bus.future_result_ready.connect(self._on_result)
        bus.switch_screen.connect(self._on_screen_switch)

    # ── Slots ─────────────────────────────────────────────────────────────────

    @pyqtSlot(str, str)
    def _on_step_update(self, step_key: str, display_text: str):
        if step_key == "birthdate":
            self._pill_birth.set_active()
            self._pill_color.set_inactive()
            self._pill_done.set_inactive()
            self._instruction.setText(display_text)
            self._orb.start_pulse()

        elif step_key == "color":
            self._pill_birth.set_done()
            self._pill_color.set_active()
            self._pill_done.set_inactive()
            self._instruction.setText(display_text)

        elif step_key == "result":
            # Will be overridden by _on_result — just mark pill
            self._pill_birth.set_done()
            self._pill_color.set_done()
            self._pill_done.set_active()

    @pyqtSlot(str)
    def _on_result(self, message: str):
        self._orb.stop_pulse()
        self._pill_done.set_done()
        # Show message (wrapped)
        self._instruction.setFont(QFont("Helvetica Neue", 15))
        self._instruction.setStyleSheet(f"color: #DDDDDD; background: transparent;")
        self._instruction.setText(message)

    @pyqtSlot(str)
    def _on_screen_switch(self, key: str):
        if key == "future":
            # Full reset for fresh session
            self._orb.start_pulse()
            self._pill_birth.set_inactive()
            self._pill_color.set_inactive()
            self._pill_done.set_inactive()
            self._instruction.setFont(QFont("Helvetica Neue", 19))
            self._instruction.setStyleSheet(f"color: {ACCENT_COLOR}; background: transparent;")
            self._instruction.setText("Sheesha awaits…")
