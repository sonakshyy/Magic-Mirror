"""
core/state_manager.py — Thread-safe centralized interaction state machine.

States
------
  LISTENING   → Microphone is active, awaiting input.
  THINKING    → Query received, Groq / classifier running.
  SEARCHING   → Web search in progress.
  ANSWERING   → TTS is playing, microphone MUST be paused.

Design rules
------------
* One threading.Lock protects every state transition.
* threading.Event (mic_allowed) acts as a gate:
    - set()   → microphone loop may call listen_once()
    - clear() → microphone loop blocks at mic_allowed.wait()
  Using Event.wait() instead of spin-polling means zero CPU waste.
* StateManager emits bus.state_changed so the UI updates in real-time.
* No QObject — deliberately plain Python so it can be imported and used
  from any thread without Qt event-loop concerns.
"""
from __future__ import annotations

import logging
import threading
from enum import Enum, auto

logger = logging.getLogger(__name__)


class SystemState(str, Enum):
    LISTENING = "LISTENING"
    THINKING  = "THINKING"
    SEARCHING = "SEARCHING"
    ANSWERING = "ANSWERING"


class StateManager:
    """Singleton-style state machine (one instance shared via pipeline)."""

    def __init__(self):
        self._lock  = threading.Lock()
        self._state = SystemState.LISTENING

        # Gate for the STT loop: cleared while ANSWERING, set otherwise.
        # The microphone thread blocks here — no busy-wait.
        self.mic_allowed = threading.Event()
        self.mic_allowed.set()   # start in listening mode

    # ── Public API ─────────────────────────────────────────────────────────

    @property
    def state(self) -> SystemState:
        with self._lock:
            return self._state

    def set_state(self, new_state: SystemState) -> None:
        with self._lock:
            if self._state == new_state:
                return
            old = self._state
            self._state = new_state
            self._apply_mic_gate(new_state)
            logger.info("State: %s → %s", old.value, new_state.value)

        # Emit outside the lock to avoid deadlocks if a slot re-enters
        try:
            from core.event_bus import bus
            bus.state_changed.emit(new_state.value)
        except Exception:
            pass

    def is_listening(self) -> bool:
        return self.state == SystemState.LISTENING

    # ── Internal ───────────────────────────────────────────────────────────

    def _apply_mic_gate(self, state: SystemState) -> None:
        """
        ANSWERING → block the microphone thread (Event.clear).
        All other states → unblock (Event.set).
        Called while _lock is held, so no separate lock needed here.
        """
        if state == SystemState.ANSWERING:
            self.mic_allowed.clear()
        else:
            self.mic_allowed.set()


# Module-level singleton — import and share across pipeline + voice layer.
state_mgr = StateManager()
