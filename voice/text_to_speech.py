"""
voice/text_to_speech.py — edge-tts + pygame TTS engine with sentence-level
streaming and per-voice prosody (rate / pitch) support.

── Architecture ─────────────────────────────────────────────────────────────────
  TTSEngine maintains a dedicated asyncio event loop on a background thread so
  edge-tts coroutines never touch Qt's event loop on the main thread.

  For multi-sentence responses the engine uses a pipelined playback strategy:
    • A synthesis worker thread synthesises sentences one at a time and pushes
      the resulting MP3 paths into a bounded queue (capacity: 2 pre-buffered).
    • The main speak() call drains the queue, playing each sentence as soon as
      its MP3 is ready — rather than waiting for the entire response to finish
      synthesising before any audio starts.
    • Net effect: time-to-first-audio drops from  (total synthesis time)  to
      roughly  (first sentence synthesis time), typically 1.0 – 1.5 s instead
      of 3 – 5 s for a three-sentence reply.

── Voice prosody ─────────────────────────────────────────────────────────────
  Rate and pitch are looked up per voice name from config.VOICE_PROSODY.
  The public API (speak / cancel) is unchanged — no callers need updating.

── Voice names (same as before) ────────────────────────────────────────────────
  Smarty / EN  -> en-CA-LiamNeural
  Smarty / HI  -> hi-IN-MadhurNeural
  Sweety / EN  -> en-CA-ClaraNeural
  Sweety / HI  -> hi-IN-SwaraNeural
"""
from __future__ import annotations

import asyncio
import logging
import os
import queue
import re
import tempfile
import threading
import time

from core.config import VOICE_PROSODY
from core.event_bus import bus

logger = logging.getLogger(__name__)

# ── pygame init ───────────────────────────────────────────────────────────────
try:
    import pygame
    pygame.mixer.pre_init(frequency=44100, size=-16, channels=1, buffer=512)
    pygame.mixer.init()
    _PYGAME_OK = True
except Exception as _err:
    logger.warning("pygame init failed: %s — TTS will be silent.", _err)
    _PYGAME_OK = False

# ── edge-tts availability ─────────────────────────────────────────────────────
try:
    import edge_tts
    _EDGE_OK = True
except ImportError:
    logger.warning("edge-tts not installed — TTS disabled.")
    _EDGE_OK = False

# ── Sentence splitter ─────────────────────────────────────────────────────────
# Split on sentence-ending punctuation followed by whitespace, or end-of-string.
# Handles English (. ! ?), Hindi (।), and ellipsis (...) gracefully.
_SENTENCE_SPLIT_RE = re.compile(
    r'(?<=[.!?।])\s+'           # after . ! ? । followed by space
    r'|(?<=\.\.\.)\s+'          # after ellipsis followed by space
)

# Minimum character count for a sentence chunk to be emitted independently.
# Short fragments (e.g. "Oh.") are merged with the next chunk to avoid the
# overhead of a separate edge-tts network call for a tiny piece of text.
_MIN_CHUNK_LEN = 25

# Number of pre-synthesised MP3 paths to buffer ahead of the player.
# 2 means the worker can synthesise up to 2 sentences ahead while the player
# is busy with the current one — avoids the player ever sitting idle.
_SYNTH_QUEUE_DEPTH = 2

# Maximum seconds to wait for a single sentence synthesis call.
_SYNTH_TIMEOUT_S = 15


# ── Async synthesis helper ────────────────────────────────────────────────────

async def _synthesize_to_file(
    text: str,
    voice: str,
    path: str,
    rate: str = "+0%",
    pitch: str = "+0Hz",
) -> None:
    """Async: generate speech with edge-tts and save to *path* (MP3)."""
    communicate = edge_tts.Communicate(text, voice, rate=rate, pitch=pitch)
    await communicate.save(path)


# ── Engine ────────────────────────────────────────────────────────────────────

class TTSEngine:
    """
    Thread-safe TTS engine — one utterance at a time.

    Public API
    ----------
    speak(text, voice_name)  — synthesise and play; blocks until done.
                               Safe to call from any worker thread.
    cancel()                 — interrupt current playback immediately.
    """

    def __init__(self):
        self._lock        = threading.Lock()
        self._cancel      = threading.Event()
        # Dedicated asyncio loop for edge-tts coroutines.  Lives on its own
        # daemon thread so it never interferes with Qt's event loop.
        self._loop        = asyncio.new_event_loop()
        self._loop_thread = threading.Thread(
            target=self._run_loop, daemon=True, name="edge-tts-loop"
        )
        self._loop_thread.start()

    def _run_loop(self) -> None:
        asyncio.set_event_loop(self._loop)
        self._loop.run_forever()

    # ── Public API ────────────────────────────────────────────────────────────

    def speak(self, text: str, voice_name: str) -> None:
        """
        Synthesise *text* with *voice_name* and block until playback finishes.

        For single-sentence (or very short) text, the standard single-shot
        synthesis path is used.  For multi-sentence text, the pipelined path
        overlaps synthesis of the next sentence with playback of the current
        one, significantly reducing time-to-first-audio.
        """
        if not text or not text.strip():
            return
        if not _EDGE_OK or not _PYGAME_OK:
            logger.warning("TTS unavailable — skipping: %s", text[:40])
            return

        with self._lock:
            self._cancel.clear()
            try:
                bus.tts_started.emit()
            except RuntimeError:
                return  # bus destroyed during shutdown

            try:
                sentences = _split_sentences(text)
                if len(sentences) <= 1:
                    self._do_speak_single(text, voice_name)
                else:
                    self._do_speak_pipelined(sentences, voice_name)
            except Exception as exc:
                logger.error("TTS error: %s", exc)
            finally:
                try:
                    bus.tts_finished.emit()
                except RuntimeError:
                    pass

    def cancel(self) -> None:
        """Interrupt current playback immediately."""
        self._cancel.set()
        if _PYGAME_OK:
            try:
                pygame.mixer.music.stop()
            except Exception:
                pass

    # ── Single-shot path (short / single-sentence text) ──────────────────────

    def _do_speak_single(self, text: str, voice_name: str) -> None:
        """Synthesise the full *text* in one call, then play."""
        rate, pitch = VOICE_PROSODY.get(voice_name, ("+0%", "+0Hz"))
        tmp = tempfile.NamedTemporaryFile(suffix=".mp3", delete=False)
        tmp_path = tmp.name
        tmp.close()
        try:
            future = asyncio.run_coroutine_threadsafe(
                _synthesize_to_file(text, voice_name, tmp_path, rate, pitch),
                self._loop,
            )
            future.result(timeout=_SYNTH_TIMEOUT_S)

            if self._cancel.is_set():
                return

            self._ensure_mixer()
            self._play_mp3(tmp_path)
        finally:
            _safe_unlink(tmp_path)

    # ── Pipelined path (multi-sentence text) ─────────────────────────────────

    def _do_speak_pipelined(self, sentences: list[str], voice_name: str) -> None:
        """
        Overlap synthesis and playback across sentences.

        A background worker synthesises sentences sequentially and pushes the
        resulting MP3 paths into a bounded queue.  The calling thread drains
        the queue, playing each sentence as soon as its MP3 is ready.

        Throughput model for a 3-sentence response (each ~1.5 s synthesis,
        ~1.5 s playback):
          Without pipeline: 4.5 s synth + 4.5 s play = 9.0 s, audio at 4.5 s
          With pipeline:    first audio at 1.5 s,       total  ~6.0 s
        """
        rate, pitch = VOICE_PROSODY.get(voice_name, ("+0%", "+0Hz"))
        synth_q: queue.Queue[str | None] = queue.Queue(maxsize=_SYNTH_QUEUE_DEPTH)

        def synthesis_worker() -> None:
            for sentence in sentences:
                if self._cancel.is_set():
                    break
                tmp = tempfile.NamedTemporaryFile(suffix=".mp3", delete=False)
                path = tmp.name
                tmp.close()
                try:
                    fut = asyncio.run_coroutine_threadsafe(
                        _synthesize_to_file(sentence, voice_name, path, rate, pitch),
                        self._loop,
                    )
                    fut.result(timeout=_SYNTH_TIMEOUT_S)
                    synth_q.put(path)
                except Exception as exc:
                    logger.error("Sentence synthesis failed: %s", exc)
                    _safe_unlink(path)
                    # Don't crash the whole utterance — skip this sentence
            synth_q.put(None)   # sentinel: no more sentences

        worker_thread = threading.Thread(
            target=synthesis_worker, daemon=True, name="tts-synth-worker"
        )
        worker_thread.start()

        self._ensure_mixer()
        while True:
            try:
                path = synth_q.get(timeout=_SYNTH_TIMEOUT_S + 2)
            except queue.Empty:
                logger.warning("TTS pipeline: synthesis worker timed out — stopping playback")
                break

            if path is None or self._cancel.is_set():
                break

            try:
                self._play_mp3(path)
            finally:
                _safe_unlink(path)

        worker_thread.join(timeout=5)

    # ── Playback helper ───────────────────────────────────────────────────────

    def _play_mp3(self, path: str) -> None:
        """Load and play an MP3; poll cancel flag every 100 ms."""
        if not pygame.mixer.get_init():
            pygame.mixer.init()
        try:
            pygame.mixer.music.load(path)
            pygame.mixer.music.set_volume(0.9)
            pygame.mixer.music.play()
        except Exception as exc:
            logger.error("pygame playback error: %s", exc)
            return

        while pygame.mixer.music.get_busy():
            if self._cancel.is_set():
                pygame.mixer.music.stop()
                break
            time.sleep(0.1)

    def _ensure_mixer(self) -> None:
        """Re-initialise pygame mixer if it was not started or was reset."""
        if not pygame.mixer.get_init():
            pygame.mixer.pre_init(frequency=44100, size=-16, channels=1, buffer=512)
            pygame.mixer.init()


# ── Module-level helpers ──────────────────────────────────────────────────────

def _split_sentences(text: str) -> list[str]:
    """
    Split *text* into a list of sentence chunks suitable for pipelined TTS.

    Short fragments (under _MIN_CHUNK_LEN chars) are merged with the
    following chunk to avoid spawning a separate network call for tiny pieces.
    Returns a list with at least one element.
    """
    raw_parts = _SENTENCE_SPLIT_RE.split(text.strip())
    chunks: list[str] = []
    buffer = ""
    for part in raw_parts:
        part = part.strip()
        if not part:
            continue
        if buffer:
            buffer = f"{buffer} {part}"
        else:
            buffer = part
        # Emit the buffer only when it has grown past the minimum length
        if len(buffer) >= _MIN_CHUNK_LEN:
            chunks.append(buffer)
            buffer = ""
    if buffer:
        # Merge any remaining short tail into the last chunk, or emit alone
        if chunks:
            chunks[-1] = f"{chunks[-1]} {buffer}"
        else:
            chunks.append(buffer)
    return chunks if chunks else [text]


def _safe_unlink(path: str) -> None:
    """Delete a temp file, ignoring errors (e.g. already deleted)."""
    try:
        os.unlink(path)
    except OSError:
        pass
