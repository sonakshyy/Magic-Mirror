"""
core/event_bus.py — Singleton PyQt5 signal bus for decoupled inter-module comms.

Usage:
    from core.event_bus import bus
    bus.speech_recognized.connect(my_slot)
    bus.speech_recognized.emit("hello", "en")
"""
from PyQt5.QtCore import QObject, pyqtSignal


class _EventBus(QObject):
    # ── Voice pipeline ────────────────────────────────────────────────────────
    wake_detected      = pyqtSignal(str)        # assistant_name
    speech_recognized  = pyqtSignal(str, str)   # text, lang_code
    intent_classified  = pyqtSignal(str, str)   # intent, raw_text
    response_ready     = pyqtSignal(str, str)   # response_text, lang_code
    tts_started        = pyqtSignal()
    tts_finished       = pyqtSignal()
    listening_started  = pyqtSignal()
    listening_stopped  = pyqtSignal()

    # ── Assistant management ──────────────────────────────────────────────────
    assistant_activated   = pyqtSignal(str)     # name
    assistant_deactivated = pyqtSignal()

    # ── Mode management ───────────────────────────────────────────────────────
    mode_changed = pyqtSignal(str)              # new Mode.*

    # ── UI navigation ─────────────────────────────────────────────────────────
    switch_screen = pyqtSignal(str)             # screen key
    show_subtitle = pyqtSignal(str)             # text to show on-screen
    clear_subtitle= pyqtSignal()
    weather_updated = pyqtSignal(dict)          # weather data dict
    show_notification = pyqtSignal(str, int)    # text, duration_ms

    # ── Game events ───────────────────────────────────────────────────────────
    game_selected = pyqtSignal(str)             # game_id
    game_output   = pyqtSignal(str)             # text to display in game screen
    play_music    = pyqtSignal(str)             # file path (Antakshari)
    stop_music    = pyqtSignal()

    # ── Photo events ──────────────────────────────────────────────────────────
    capture_photo = pyqtSignal()
    photo_captured= pyqtSignal(str)             # file path
    filter_next   = pyqtSignal()                # cycle to next filter
    filter_prev   = pyqtSignal()                # cycle to previous filter
    filter_select  = pyqtSignal(int)            # jump to filter number (1-based)

    # ── Future reading events ─────────────────────────────────────────────────
    future_step_update  = pyqtSignal(str, str)   # step_key ("birthdate"|"color"|"result"), display_text
    future_result_ready = pyqtSignal(str)         # final spoken message

    # ── Game navigation ───────────────────────────────────────────────────────
    game_exit = pyqtSignal()                      # emitted when a game exits → return to selector

    # ── System ────────────────────────────────────────────────────────────────
    error_occurred = pyqtSignal(str)
    shutdown       = pyqtSignal()

    # ── Interaction state (LISTENING / THINKING / SEARCHING / ANSWERING) ─────
    state_changed  = pyqtSignal(str)   # SystemState.value string


# Singleton instance — import this everywhere
bus = _EventBus()