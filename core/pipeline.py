"""
core/pipeline.py — Central orchestrator with 3-level query routing.

Flow for every recognised utterance:
  +─────────────────────────────────────────────────────────+
  |  LEVEL 1 — Keyword gate (instant, no network)           |
  |    WAKE   -> activate/switch assistant                   |
  |    EXIT   -> deactivate -> IDLE screen                  |
  |    COMMAND-> open feature / navigate (games, photo ...)  |
  +──────────────+──────────────────────────────────────────+
                 |  (nothing matched)
  +──────────────v──────────────────────────────────────────+
  |  LEVEL 2 — Groq single-token classifier                 |
  |    Ask: "Is this REALTIME or GENERAL?"                  |
  +──────────────+──────────────────────────────────────────+
          +──────+──────+
          v             v
  +───────────────+  +──────────────────────────+
  |   REALTIME    |  |   GENERAL                |
  |               |  |                          |
  | Google search |  | Groq directly            |
  |    +          |  +──────────────────────────+
  | Feed snippets |
  | + query -> Groq|
  +───────────────+

── Latency optimisations (this file only) ──────────────────────────────────────
The main source of perceived latency was sequential execution:
  speak("searching...") [blocks ~2-3 s]  →  search() [blocks ~2-3 s]  →  Groq  → speak()

Now: search() is dispatched to a ThreadPoolExecutor worker BEFORE the
announcement TTS starts. The TTS and the network request run in parallel.
By the time the short announcement finishes playing, the search results are
often already available — eliminating ~2-3 seconds of dead wait time.

The same pattern is applied to the web-search fallback in _handle_general.

No other logic has been changed.
"""
from __future__ import annotations

import concurrent.futures
import logging

from PyQt5.QtCore import QObject, QRunnable, QThreadPool, pyqtSlot

from core.config import Intent, Mode
from core.event_bus import bus
from core.mode_manager import ModeManager
from core.assistant_manager import AssistantManager
from core.intent_classifier import IntentClassifier
from core.state_manager import state_mgr, SystemState

logger = logging.getLogger(__name__)


class _Worker(QRunnable):
    def __init__(self, fn, *args, **kwargs):
        super().__init__()
        self._fn, self._args, self._kwargs = fn, args, kwargs
        self.setAutoDelete(True)

    def run(self):
        try:
            self._fn(*self._args, **self._kwargs)
        except Exception as exc:
            logger.exception("Pipeline worker error: %s", exc)
            try:
                bus.error_occurred.emit(str(exc))
            except RuntimeError:
                pass


class Pipeline(QObject):

    def __init__(
        self,
        mode_manager: ModeManager,
        assistant_manager: AssistantManager,
        intent_classifier: IntentClassifier,
    ):
        super().__init__()
        self.mode   = mode_manager
        self.asst   = assistant_manager
        self.intent = intent_classifier
        self.pool   = QThreadPool.globalInstance()

        # Lazy-init heavy objects
        self._tts    = None
        self._llm    = None
        self._rt     = None
        self._search = None
        self._games: dict = {}
        self._future = None

        # Active game engine (set when a game is running, None otherwise)
        self._active_game = None

        self._connect_signals()

    # ── Lazy accessors ────────────────────────────────────────────────────────

    @property
    def tts(self):
        if self._tts is None:
            from voice.text_to_speech import TTSEngine
            self._tts = TTSEngine()
        return self._tts

    @property
    def llm(self):
        if self._llm is None:
            from ai.groq_client import GroqClient
            self._llm = GroqClient()
            self.intent.set_llm(self._llm)
        return self._llm

    @property
    def rt(self):
        if self._rt is None:
            from ai.real_time import RealTimeData
            self._rt = RealTimeData()
        return self._rt

    @property
    def search(self):
        if self._search is None:
            from ai.web_search import search_snippets
            self._search = search_snippets
        return self._search

    @property
    def future(self):
        if self._future is None:
            from features.future_reading.future_reader import FutureReader
            self._future = FutureReader(self)
        return self._future

    def game_engine(self, game_id: str):
        if game_id not in self._games:
            from features.games.game_engine import get_game
            self._games[game_id] = get_game(game_id, self)
        return self._games[game_id]

    def set_active_game(self, game_id: str | None):
        """Called by game engine or command handler to register the currently running game."""
        self._active_game = game_id

    # ── Signal wiring ─────────────────────────────────────────────────────────

    def _connect_signals(self):
        bus.speech_recognized.connect(self._on_speech)
        bus.wake_detected.connect(self._on_wake)
        bus.shutdown.connect(self._shutdown)

    @pyqtSlot(str)
    def _on_wake(self, payload: str):
        self.pool.start(_Worker(self._handle_wake, payload, "en"))

    @pyqtSlot(str, str)
    def _on_speech(self, text: str, lang: str):
        self.pool.start(_Worker(self._handle_speech, text, lang))

    # ── L1 / L2 / L3 routing ─────────────────────────────────────────────────

    def _handle_speech(self, text: str, lang: str):
        if not text.strip():
            return

        # ── State gate: discard stale input buffered while AI was speaking ─────
        if state_mgr.state == SystemState.ANSWERING:
            logger.debug("Dropping stale input during ANSWERING: '%s'", text[:40])
            return

        state_mgr.set_state(SystemState.THINKING)

        _ = self.llm  # ensure LLM ready for L2 classification

        # ── GAME MODE fast-path — skip classifier entirely for speed ──────────
        # Route all game input directly to the engine without calling Groq.
        # Global exit / wake keywords still fall through to normal routing.
        if self.mode.mode == Mode.GAME and self._active_game is not None:
            t_lower = text.lower()
            is_global = any(kw in t_lower for kw in [
                "exit", "wapas", "band karo", "go back", "smarty", "sweety"
            ])
            if not is_global:
                try:
                    eng = self._games.get(self._active_game)
                    if eng is not None:
                        eng.handle_input(text, "hi")
                        state_mgr.set_state(SystemState.LISTENING)
                        return
                except Exception as exc:
                    logger.exception("Game handle_input error: %s", exc)

        # ── FUTURE MODE fast-path — route to FutureReader state machine ───────
        if self.mode.mode == Mode.FUTURE:
            t_lower = text.lower()
            is_global = any(kw in t_lower for kw in [
                "exit", "wapas", "band karo", "go back", "smarty", "sweety"
            ])
            if not is_global:
                try:
                    self.future.handle_input(text, lang)
                    state_mgr.set_state(SystemState.LISTENING)
                    return
                except Exception as exc:
                    logger.exception("Future handle_input error: %s", exc)

        intent, payload = self.intent.classify(text)

        if intent not in (Intent.WAKE, Intent.EXIT):
            if not self.mode.is_intent_allowed(intent):
                logger.debug("Blocked intent=%s in mode=%s", intent, self.mode.mode)
                return

        bus.intent_classified.emit(intent, payload)
        logger.info("▶ intent=%-10s  lang=%s  payload='%s'", intent, lang, payload[:60])

        if   intent == Intent.WAKE:     self._handle_wake(payload, lang)
        elif intent == Intent.EXIT:     self._handle_exit(lang)
        elif intent == Intent.COMMAND:  self._handle_command(payload, lang)
        elif intent == Intent.REALTIME: self._handle_realtime(text, lang)
        elif intent == Intent.GENERAL:  self._handle_general(text, lang)

    # ── WAKE ─────────────────────────────────────────────────────────────────

    def _handle_wake(self, payload: str, lang: str = "en"):
        """
        Activate (or silently re-confirm) a persona, then route any inline query.

        Payload formats:
          "sweety"                   — plain wake, no question
          "sweety|what is the time"  — wake + inline question in one breath
        """
        if "|" in payload:
            assistant_name, inline_query = payload.split("|", 1)
            inline_query = inline_query.strip()
        else:
            assistant_name = payload
            inline_query = ""

        msg = self.asst.activate(assistant_name, lang)
        if msg:
            self._speak_and_show(msg, lang)

        self.mode.set_mode(Mode.NORMAL)
        bus.switch_screen.emit("assistant")

        if inline_query:
            logger.info("Wake+query: routing inline '%s' [lang=%s]", inline_query[:60], lang)
            self._handle_speech(inline_query, lang)

    # ── EXIT ─────────────────────────────────────────────────────────────────

    def _handle_exit(self, lang: str):
        # If exiting from FUTURE mode, reset the reader state
        if self.mode.mode == Mode.FUTURE and self._future is not None:
            self._future._state = self._future._STATE_IDLE

        # If exiting from GAME mode, clean up active game
        if self.mode.mode == Mode.GAME and self._active_game:
            try:
                eng = self._games.get(self._active_game)
                if eng is not None:
                    eng.stop()
            except Exception:
                pass
            self._active_game = None
            self._games.clear()

        msg = self.asst.deactivate(lang)
        if msg:
            self._speak_and_show(msg, lang)
        self.mode.set_mode(Mode.IDLE)
        bus.switch_screen.emit("idle")

    # ── L1 COMMAND ───────────────────────────────────────────────────────────

    def _handle_command(self, tag: str, lang: str):
        logger.info("COMMAND tag=%s", tag)

        if tag == "open_games":
            # Stop any currently running game cleanly
            if self._active_game and self._active_game in self._games:
                try:
                    self._games[self._active_game].stop()
                except Exception:
                    pass
            # Reset selector so it starts fresh
            if "selector" in self._games:
                del self._games["selector"]
            self.mode.set_mode(Mode.GAME)
            bus.switch_screen.emit("games")
            # Launch the GameSelector — it asks "konsa game khelna hai?"
            self._active_game = "selector"
            selector = self.game_engine("selector")
            selector.start("hi")
            return

        if tag == "open_photo":
            self.mode.set_mode(Mode.PHOTO)
            bus.switch_screen.emit("photo")
            self._speak_and_show(
                "Photobooth ready! Smile karo!" if lang == "hi"
                else "Photobooth is ready! Say 'take photo' to capture.",
                lang,
            )
            return

        if tag == "open_invisible":
            self.mode.set_mode(Mode.INVISIBLE)
            bus.switch_screen.emit("invisible")
            return

        if tag == "open_future":
            self.mode.set_mode(Mode.FUTURE)
            bus.switch_screen.emit("future")
            self.future.start(lang)
            return

        if tag.startswith("game:"):
            game_id = tag[5:]
            # If this exact game is already running, ignore the duplicate trigger
            if self.mode.mode == Mode.GAME and self._active_game == game_id:
                logger.debug("game:%s already active — ignoring duplicate trigger", game_id)
                return
            # Stop any currently running game
            if self._active_game and self._active_game in self._games:
                try:
                    self._games[self._active_game].stop()
                except Exception:
                    pass
                if self._active_game in self._games:
                    del self._games[self._active_game]
            self._active_game = game_id
            if self.mode.mode == Mode.GAME:
                bus.game_selected.emit(game_id)
                self.game_engine(game_id).start("hi")
            else:
                self.mode.set_mode(Mode.GAME)
                bus.switch_screen.emit("games")
                bus.game_selected.emit(game_id)
                self.game_engine(game_id).start("hi")
            return

        if tag == "capture_photo":
            if self.mode.mode == Mode.PHOTO:
                bus.capture_photo.emit()
            return

        if tag == "filter_next":
            if self.mode.mode == Mode.PHOTO:
                bus.filter_next.emit()
            return

        if tag == "filter_prev":
            if self.mode.mode == Mode.PHOTO:
                bus.filter_prev.emit()
            return

        if tag.startswith("filter_num:"):
            if self.mode.mode == Mode.PHOTO:
                try:
                    num = int(tag.split(":")[1])
                    bus.filter_select.emit(num)
                except ValueError:
                    pass
            return

        if tag == "go_back":
            self._go_back(lang)
            return

        if tag == "become_visible":
            self.mode.set_mode(Mode.NORMAL)
            bus.switch_screen.emit("assistant")
            return

    def _go_back(self, lang: str):
        # Stop any running game
        if self._active_game and self._active_game in self._games:
            try:
                self._games[self._active_game].stop()
            except Exception:
                pass
        self._active_game = None
        self.mode.set_mode(Mode.NORMAL)
        bus.switch_screen.emit("assistant")
        self._speak_and_show(
            "Wapas aa gaye!" if lang == "hi" else "Back to the mirror.",
            lang,
        )

    # ── L3a REALTIME — web search + Groq synthesis ────────────────────────────
    #
    # OPTIMISATION: The web search is dispatched to a ThreadPoolExecutor worker
    # before the announcement TTS starts.  Because TTS synthesis + playback
    # takes roughly 2-3 seconds, and the web search also takes 2-3 seconds,
    # the two operations run concurrently.  By the time the short announcement
    # finishes playing the search result is often already available — saving
    # ~2-3 seconds of dead wait per query.

    def _handle_realtime(self, text: str, lang: str):
        t = text.lower()

        # Dedicated fast-path for weather and time (own APIs, no search needed)
        if any(k in t for k in ["weather", "mausam", "temperature", "garmi", "sardi", "barish"]):
            self._handle_weather(text, lang)
            return
        if any(k in t for k in ["time", "samay", "kitne baje"]):
            self._handle_time_date(text, lang)
            return

        # ── Parallel: start search NOW, speak announcement concurrently ───────
        announcement = (
            "Ek second, dhundh raha hoon..." if lang == "hi"
            else "Let me search that for you..."
        )

        state_mgr.set_state(SystemState.SEARCHING)
        with concurrent.futures.ThreadPoolExecutor(max_workers=1) as executor:
            # Search runs in a worker thread from this point forward.
            search_future = executor.submit(self.search, text, 5)

            # Speak the announcement while the search is in progress.
            # This call blocks for ~2-3 s (TTS synthesis + playback),
            # during which the search request is executing in parallel.
            self._speak_and_show(announcement, lang)

            # By now, the search has had the full announcement duration to run.
            # result() will block for any remaining time (typically <0.5 s).
            context = search_future.result()

        logger.info("Search context for '%s': %d chars", text[:40], len(context))

        if context:
            response = self.llm.synthesize_from_context(text, context, lang)
        else:
            logger.warning("Empty search context — Groq falling back to training data")
            response = self.llm.chat(
                f"(Respond in {'Hindi or Hinglish' if lang == 'hi' else 'English'}) {text}",
                self.asst.get_system_prompt(),
                max_tokens=300,
            )

        self._speak_and_show(response, lang)

    def _handle_weather(self, text: str, lang: str):
        data = self.rt.get_weather()
        if data:
            bus.weather_updated.emit(data)
            context = (
                f"Current weather in {data['city']}: "
                f"{data['temp']}°C, {data['description']}, "
                f"humidity {data['humidity']}%, wind {data['wind_speed']} m/s."
            )
        else:
            context = "Weather data unavailable right now."

        prompt = (
            f"User asked (respond in {'Hindi or Hinglish' if lang == 'hi' else 'English'}): {text}\n\n"
            f"Live data: {context}\n\n"
            "Answer naturally in 1-2 sentences."
        )
        response = self.llm.chat(prompt, self.asst.get_system_prompt())
        self._speak_and_show(response, lang)

    def _handle_time_date(self, text: str, lang: str):
        from datetime import datetime
        now = datetime.now()
        context = (
            f"Current time is {now.strftime('%I:%M %p')}, "
            f"today is {now.strftime('%A, %B %d %Y')}."
        )
        prompt = (
            f"User asked (respond in {'Hindi or Hinglish' if lang == 'hi' else 'English'}): {text}\n\n"
            f"{context}\n\nAnswer in one sentence."
        )
        response = self.llm.chat(prompt, self.asst.get_system_prompt())
        self._speak_and_show(response, lang)

    # ── L3b GENERAL — Groq with confidence gate -> search fallback ───────────
    #
    # OPTIMISATION (fallback path only): when Groq returns [UNSURE], the web
    # search is dispatched immediately and runs in parallel with the short
    # "verifying..." announcement TTS, saving ~2-3 seconds on uncertain queries.

    def _handle_general(self, text: str, lang: str):
        """
        Ask Groq for an answer AND a confidence flag.
        If Groq says [UNSURE], automatically run a web search and synthesize
        from real content instead of potentially stale training knowledge.
        """
        lang_prefix = "(Respond in Hindi or Hinglish) " if lang == "hi" else ""
        query = f"{lang_prefix}{text}"

        answer, is_confident = self.llm.chat_with_confidence(
            query,
            system_prompt=self.asst.get_system_prompt(),
            max_tokens=300,
        )
        logger.info("Groq confidence=%s  answer='%s'", is_confident, answer[:60])

        if is_confident:
            # Groq is sure — speak directly, no search needed
            self._speak_and_show(answer, lang)
        else:
            # Groq is unsure — parallel: start search, speak verification notice
            logger.info("Groq unsure -> triggering web search fallback for: '%s'", text[:50])
            announcement = (
                "Ek second, confirm kar leta hoon..." if lang == "hi"
                else "Let me verify that online..."
            )

            with concurrent.futures.ThreadPoolExecutor(max_workers=1) as executor:
                search_future = executor.submit(self.search, text, 5)
                state_mgr.set_state(SystemState.SEARCHING)
                self._speak_and_show(announcement, lang)
                context = search_future.result()

            logger.info("Fallback search context: %d chars", len(context))

            if context:
                response = self.llm.synthesize_from_context(text, context, lang)
            else:
                caveat = (
                    " (Note: this may not be fully up to date)"
                    if lang == "en" else
                    " (ye bilkul latest information nahi bhi ho sakti)"
                )
                response = answer + caveat

            self._speak_and_show(response, lang)

    # ── Utility ───────────────────────────────────────────────────────────────

    def _speak_and_show(self, text: str, lang: str):
        voice = self.asst.get_voice(lang)
        # ── Transition to ANSWERING — mic gate closes here ────────────────────
        state_mgr.set_state(SystemState.ANSWERING)
        try:
            bus.show_subtitle.emit(text)
            bus.response_ready.emit(text, lang)
        except RuntimeError:
            state_mgr.set_state(SystemState.LISTENING)
            return
        self.tts.speak(text, voice)
        try:
            bus.clear_subtitle.emit()
        except RuntimeError:
            pass
        # ── TTS done — reopen mic gate ────────────────────────────────────────
        state_mgr.set_state(SystemState.LISTENING)

    def speak(self, text: str, lang: str = "en"):
        """Public helper for feature modules."""
        self._speak_and_show(text, lang)

    def _shutdown(self):
        logger.info("Pipeline shutting down.")