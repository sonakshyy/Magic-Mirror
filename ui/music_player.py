"""
ui/music_player.py — Background music player for Antakshari.

Shares the pygame.mixer that text_to_speech.py already initialised.
Uses a separate pygame Channel (channel 1) so Antakshari music can
play independently of TTS which uses pygame.mixer.music (channel 0).
This prevents the two from ever stepping on each other.

Wired to bus.play_music and bus.stop_music signals.
"""
from __future__ import annotations

import logging
from PyQt5.QtCore import QObject, pyqtSlot

from core.event_bus import bus

logger = logging.getLogger(__name__)

try:
    import pygame
    # pygame.mixer is already initialised by TTSEngine at import time.
    # Reserve channel 1 for music so it never blocks TTS (channel 0 / music stream).
    pygame.mixer.set_num_channels(8)
    _MUSIC_CHANNEL = pygame.mixer.Channel(1)
    _PYGAME_OK = True
except Exception as exc:
    logger.warning("pygame channel setup failed: %s — Antakshari music disabled.", exc)
    _PYGAME_OK = False


class MusicPlayer(QObject):
    def __init__(self, parent=None):
        super().__init__(parent)
        bus.play_music.connect(self.play)
        bus.stop_music.connect(self.stop)

    @pyqtSlot(str)
    def play(self, filepath: str) -> None:
        if not _PYGAME_OK:
            logger.warning("Music playback disabled — pygame unavailable.")
            return
        try:
            sound = pygame.mixer.Sound(filepath)
            _MUSIC_CHANNEL.set_volume(0.8)
            _MUSIC_CHANNEL.play(sound)
            logger.info("Antakshari playing: %s", filepath)
        except Exception as exc:
            logger.error("Music play error: %s", exc)

    @pyqtSlot()
    def stop(self) -> None:
        if not _PYGAME_OK:
            return
        try:
            _MUSIC_CHANNEL.stop()
        except Exception:
            pass
