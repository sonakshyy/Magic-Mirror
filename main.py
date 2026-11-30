"""
main.py — Smart Mirror entry point.

Boot sequence:
  1. Configure logging.
  2. Create QApplication.
  3. Instantiate all core managers.
  4. Instantiate Pipeline (connects bus signals).
  5. Create MirrorApp (Qt window + screens).
  6. Start MusicPlayer.
  7. Start WakeWordDetector (QThread).
  8. Enter Qt event loop.
"""
import sys
import logging
import signal

from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import Qt

from core.config import LOG_LEVEL
from core.event_bus import bus


def _configure_logging():
    level = getattr(logging, LOG_LEVEL.upper(), logging.INFO)
    logging.basicConfig(
        level=level,
        format="%(asctime)s  %(levelname)-8s  %(name)s:%(lineno)d  %(message)s",
        datefmt="%H:%M:%S",
    )
    # Silence noisy third-party loggers
    for noisy in ("urllib3", "httpx", "httpcore", "groq"):
        logging.getLogger(noisy).setLevel(logging.WARNING)


def main():
    _configure_logging()
    logger = logging.getLogger(__name__)
    logger.info("=== Smart Mirror booting ===")

    # Allow Ctrl+C to exit cleanly
    signal.signal(signal.SIGINT, signal.SIG_DFL)

    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling)  # must be before QApplication()
    app = QApplication(sys.argv)
    app.setStyle("Fusion")

    # ── Core managers ─────────────────────────────────────────────────────────
    from core.mode_manager      import ModeManager
    from core.assistant_manager import AssistantManager
    from core.intent_classifier import IntentClassifier
    from core.pipeline          import Pipeline

    mode_mgr  = ModeManager()
    asst_mgr  = AssistantManager()
    intent_cl = IntentClassifier()
    pipeline  = Pipeline(mode_mgr, asst_mgr, intent_cl)

    # ── Qt window ─────────────────────────────────────────────────────────────
    from ui.app import MirrorApp
    window = MirrorApp()

    # ── Music player ──────────────────────────────────────────────────────────
    from ui.music_player import MusicPlayer
    music_player = MusicPlayer()   # noqa — keeps reference alive

    # ── Voice pipeline ────────────────────────────────────────────────────────
    from voice.wake_word import WakeWordDetector
    detector = WakeWordDetector(mode_mgr, asst_mgr)
    detector.start()

    # ── Shutdown hook ─────────────────────────────────────────────────────────
    def _shutdown():
        logger.info("Shutting down…")
        detector.stop()
        detector.wait(3000)
        app.quit()

    bus.shutdown.connect(_shutdown)
    app.aboutToQuit.connect(_shutdown)

    logger.info("Smart Mirror is live. Listening for wake word…")
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
