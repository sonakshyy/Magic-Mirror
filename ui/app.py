"""
ui/app.py — Root PyQt5 application.

Responsibilities:
  • Create fullscreen black window (no cursor, no title bar).
  • Host a QStackedWidget with all screens.
  • Wire bus.switch_screen signal to screen transitions (with opacity fade).
  • Start weather refresh timer.
"""
import logging
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QStackedWidget, QWidget,
)
from PyQt5.QtCore import Qt, QTimer, QPropertyAnimation, QEasingCurve
from PyQt5.QtGui import QCursor

from core.config import TRANSITION_MS, BG_COLOR
from core.event_bus import bus

logger = logging.getLogger(__name__)


class MirrorApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self._setup_window()
        self._build_screens()
        self._connect_signals()
        self._start_weather_timer()

    # ── Window setup ──────────────────────────────────────────────────────────

    def _setup_window(self):
        self.setWindowTitle("Smart Mirror")
        self.setStyleSheet(f"background-color: {BG_COLOR};")
        self.showFullScreen()
        QApplication.setOverrideCursor(QCursor(Qt.BlankCursor))

    # ── Screen registry ───────────────────────────────────────────────────────

    def _build_screens(self):
        from ui.screens.idle_screen      import IdleScreen
        from ui.screens.assistant_screen import AssistantScreen
        from ui.screens.games_screen     import GamesScreen
        from ui.screens.photobooth_screen import PhotoboothScreen
        from ui.screens.invisible_screen import InvisibleScreen
        from ui.screens.future_screen    import FutureScreen

        self._stack = QStackedWidget(self)
        self.setCentralWidget(self._stack)

        self._screens = {
            "idle":      IdleScreen(),
            "assistant": AssistantScreen(),
            "games":     GamesScreen(),
            "photo":     PhotoboothScreen(),
            "invisible": InvisibleScreen(),
            "future":    FutureScreen(),
        }

        for screen in self._screens.values():
            self._stack.addWidget(screen)

        self._stack.setCurrentWidget(self._screens["idle"])

    # ── Signal wiring ─────────────────────────────────────────────────────────

    def _connect_signals(self):
        bus.switch_screen.connect(self._switch_screen)
        bus.shutdown.connect(self.close)

    # ── Screen transitions ────────────────────────────────────────────────────

    def _switch_screen(self, key: str):
        target = self._screens.get(key)
        if target is None:
            logger.warning("Unknown screen: %s", key)
            return
        if self._stack.currentWidget() is target:
            return

        self._fade_to(target)

    def _fade_to(self, target_widget: QWidget):
        """Cross-fade: fade out current, switch, fade in next."""
        current = self._stack.currentWidget()

        # Fade out
        anim_out = QPropertyAnimation(current, b"windowOpacity", self)
        anim_out.setDuration(TRANSITION_MS // 2)
        anim_out.setStartValue(1.0)
        anim_out.setEndValue(0.0)
        anim_out.setEasingCurve(QEasingCurve.InQuad)

        def _do_switch():
            self._stack.setCurrentWidget(target_widget)
            anim_in = QPropertyAnimation(target_widget, b"windowOpacity", self)
            anim_in.setDuration(TRANSITION_MS // 2)
            anim_in.setStartValue(0.0)
            anim_in.setEndValue(1.0)
            anim_in.setEasingCurve(QEasingCurve.OutQuad)
            anim_in.start()

        anim_out.finished.connect(_do_switch)
        anim_out.start()

    # ── Weather refresh ───────────────────────────────────────────────────────

    def _start_weather_timer(self):
        from ai.real_time import RealTimeData
        self._rt = RealTimeData()

        def _refresh():
            from PyQt5.QtCore import QRunnable, QThreadPool
            class _W(QRunnable):
                def run(self_):
                    data = self._rt.get_weather()
                    if data:
                        bus.weather_updated.emit(data)
            QThreadPool.globalInstance().start(_W())

        self._weather_timer = QTimer(self)
        self._weather_timer.timeout.connect(_refresh)
        self._weather_timer.start(10 * 60 * 1000)   # every 10 minutes
        _refresh()   # immediate first load
