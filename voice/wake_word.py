"""
voice/wake_word.py — Continuous background listener for wake words.

Architecture:
  ┌─────────────────────────────────────────────┐
  │  WakeWordDetector (QThread)                 │
  │                                             │
  │  Loop:                                      │
  │    listen_once() → text                     │
  │    if wake_word in text → emit wake_detected│
  │    else if assistant active → emit speech   │
  └─────────────────────────────────────────────┘

This thread runs 24/7 and drives the entire voice pipeline.

── Wake-word detection changes ─────────────────────────────────────────────────
Previously used exact string matching against WAKE_TRIGGERS only, which missed
STT mishearings like "sweetie", "samrty", "smartey".

Now uses `fuzzy_wake_match()` from core.intent_classifier which handles both
exact Devanagari triggers and fuzzy Latin mishearing tolerance (threshold 0.75).

── Inline query forwarding ─────────────────────────────────────────────────────
Previously: "Sweety, what is the weather?" → wake detected → query LOST.
Now:        wake portion stripped → trailing query encoded in bus.wake_detected
            payload as "sweety|what is the weather" → pipeline routes it.
"""
import logging
from PyQt5.QtCore import QThread

from core.config import Mode
from core.event_bus import bus
# fuzzy_wake_match is the single shared detection function used by both this
# module and IntentClassifier, ensuring consistent behaviour across both paths.
from core.intent_classifier import fuzzy_wake_match

logger = logging.getLogger(__name__)


class WakeWordDetector(QThread):
    """
    Long-running thread that drives the voice pipeline.
    Requires mode_manager and assistant_manager references so it can decide
    whether to enter command-listening mode.
    """

    def __init__(self, mode_manager, assistant_manager, parent=None):
        super().__init__(parent)
        self._mode  = mode_manager
        self._asst  = assistant_manager
        self._running = True
        self._stt   = None   # lazy-init inside thread

    def stop(self):
        self._running = False

    def run(self):
        from voice.speech_to_text import STTEngine
        self._stt = STTEngine()
        logger.info("Wake word detector started.")

        while self._running:
            try:
                self._tick()
            except Exception as e:
                logger.error("WakeWord loop error: %s", e)

        logger.info("Wake word detector stopped.")

    # ── Internal ──────────────────────────────────────────────────────────────

    def _tick(self):
        # Keep STT noise filter in sync with current mode
        in_game = self._mode.mode == Mode.GAME
        if self._stt is not None:
            self._stt.set_game_mode(in_game)

        text, lang = self._stt.listen_once()
        if not text:
            return

        # ── Wake detection (fuzzy + exact Devanagari) ─────────────────────────
        # fuzzy_wake_match() returns (persona_key, trailing_query) or None.
        # trailing_query is the text after the wake word, e.g.:
        #   "Sweety, what is the weather?" → trailing = "what is the weather?"
        #   "Hey Smarty"                   → trailing = ""
        result = fuzzy_wake_match(text)
        if result:
            persona_key, trailing = result
            logger.info(
                "Wake detected → persona=%s  trailing='%s'",
                persona_key, trailing,
            )
            # Encode trailing query in payload using pipe separator.
            # Pipeline._handle_wake() parses this and routes the query.
            payload = f"{persona_key}|{trailing}" if trailing else persona_key
            bus.wake_detected.emit(payload)
            return

        # ── Forward regular speech when assistant is active ───────────────────
        if self._asst.is_active() and self._mode.mode != Mode.IDLE:
            logger.info("Speech forwarded: '%s' [%s]", text[:60], lang)
            bus.speech_recognized.emit(text, lang)