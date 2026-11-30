"""
ui/screens/photobooth_screen.py
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
Full-featured photobooth screen for the Smart Mirror.

Layout (fills the entire mirror window):
  ┌─────────────────────────────────────┬──────┐
  │                                     │  F   │
  │   LIVE COMPOSITE  (template +       │  I   │
  │   camera feed fills this area       │  L   │
  │   proportionally)                   │  T   │
  │                                     │  E   │
  │                                     │  R   │
  ├─────────────────────────────────────┤  S   │
  │  status bar  |  countdown  |  hint  │      │
  └─────────────────────────────────────┴──────┘

Voice commands (wired via event_bus):
  "open photobooth / photo / selfie / camera"  → pipeline emits switch_screen("photo")
  "take photo / capture / click photo"         → pipeline emits capture_photo
  "go back / wapas"                            → pipeline emits switch_screen("assistant")

The screen auto-starts the camera when shown and releases it when hidden.
Template aspect-ratio is preserved — the composite is letterboxed/pillarboxed
inside the available preview area so the template always looks correct.
"""

from __future__ import annotations

import logging
import os
from datetime import datetime
from pathlib import Path

import cv2
import numpy as np

from PyQt5.QtCore import Qt, QTimer, pyqtSlot
from PyQt5.QtGui import QImage, QPixmap, QFont, QColor, QPainter
from PyQt5.QtWidgets import (
    QHBoxLayout, QLabel, QScrollArea, QSizePolicy,
    QSpacerItem, QVBoxLayout, QWidget, QFrame,
)

from core.config import ASSETS_DIR, ACCENT_COLOR, FG_COLOR, BG_COLOR
from core.event_bus import bus
from ui.screens.base_screen import BaseScreen
from features.photobooth import TemplateLoader, CameraHandler, FrameCompositor

logger = logging.getLogger(__name__)

# ── Paths ──────────────────────────────────────────────────────────────────────
_IMAGES_DIR  = str(ASSETS_DIR / "images")
_CAPTURES    = ASSETS_DIR.parent / "captures"
_CAPTURES.mkdir(exist_ok=True)

# ── UI constants ───────────────────────────────────────────────────────────────
_FPS          = 30
_RAIL_W       = 90        # filter thumbnail rail width (px)
_THUMB_SIZE   = 64        # thumbnail square (px)
_COUNTDOWN    = 3

# Snapchat-like dark palette
_C_BG     = "#000000"
_C_RAIL   = "#111111"
_C_ACCENT = "#FFFC00"   # yellow
_C_DIM    = "#444444"
_C_WHITE  = "#FFFFFF"
_C_HINT   = "#333333"


# ══════════════════════════════════════════════════════════════════════════════
# Helper: rounded thumbnail
# ══════════════════════════════════════════════════════════════════════════════

def _make_thumb_pixmap(bgr_img: np.ndarray, size: int) -> QPixmap:
    """Resize image to size×size and return a rounded-rect QPixmap."""
    h, w = bgr_img.shape[:2]
    scale = size / max(w, h)
    tw, th = int(w * scale), int(h * scale)
    small = cv2.resize(bgr_img, (tw, th), interpolation=cv2.INTER_AREA)
    rgb   = cv2.cvtColor(small, cv2.COLOR_BGR2RGB)

    canvas = np.zeros((size, size, 3), dtype=np.uint8)
    canvas[:] = [17, 17, 17]
    ox = (size - tw) // 2
    oy = (size - th) // 2
    canvas[oy: oy + th, ox: ox + tw] = rgb

    qi = QImage(canvas.data, size, size, 3 * size, QImage.Format_RGB888).copy()
    src = QPixmap.fromImage(qi)

    # Rounded mask
    rounded = QPixmap(size, size)
    rounded.fill(Qt.transparent)
    painter = QPainter(rounded)
    painter.setRenderHint(QPainter.Antialiasing)
    painter.setBrush(Qt.white)
    painter.setPen(Qt.NoPen)
    painter.drawRoundedRect(0, 0, size, size, 10, 10)
    painter.setCompositionMode(QPainter.CompositionMode_SourceIn)
    painter.drawPixmap(0, 0, src)
    painter.end()
    return rounded


# ══════════════════════════════════════════════════════════════════════════════
# FilterThumbnail — one clickable filter cell in the rail
# ══════════════════════════════════════════════════════════════════════════════

class _FilterThumb(QWidget):
    def __init__(self, name: str, pixmap: QPixmap, on_click, parent=None):
        super().__init__(parent)
        self._name     = name
        self._on_click = on_click
        self._active   = False

        lay = QVBoxLayout(self)
        lay.setContentsMargins(8, 4, 8, 4)
        lay.setSpacing(2)

        self._ring = QLabel()
        self._ring.setFixedSize(_THUMB_SIZE + 6, _THUMB_SIZE + 6)
        self._ring.setAlignment(Qt.AlignCenter)
        self._ring.setStyleSheet(
            f"border: 2px solid {_C_DIM}; border-radius: 12px; background: transparent;"
        )

        self._img_lbl = QLabel(self._ring)
        self._img_lbl.setPixmap(pixmap)
        self._img_lbl.setFixedSize(_THUMB_SIZE, _THUMB_SIZE)
        self._img_lbl.move(3, 3)
        self._img_lbl.setCursor(Qt.PointingHandCursor)

        self._num = QLabel(name.replace("temp_", "#"))
        self._num.setAlignment(Qt.AlignCenter)
        self._num.setStyleSheet(f"color: {_C_DIM}; font-size: 10px; background: transparent;")

        lay.addWidget(self._ring, alignment=Qt.AlignHCenter)
        lay.addWidget(self._num)
        self.setFixedWidth(_RAIL_W)

    def set_active(self, active: bool):
        self._active = active
        color = _C_ACCENT if active else _C_DIM
        self._ring.setStyleSheet(
            f"border: 2px solid {color}; border-radius: 12px; background: transparent;"
        )

    def mousePressEvent(self, _event):
        self._on_click(self._name)


# ══════════════════════════════════════════════════════════════════════════════
# PhotoboothScreen
# ══════════════════════════════════════════════════════════════════════════════

class PhotoboothScreen(BaseScreen):
    """
    Full smart-mirror photobooth.

    Flow:
      1. Screen becomes visible → camera starts, templates load.
      2. User picks a filter (click on rail thumb).
      3. "take photo" voice command → 3-second countdown → capture.
      4. All slots filled → save button / "wapas" → go back.
    """

    def __init__(self):
        super().__init__()
        self.setStyleSheet(f"background-color: {_C_BG};")

        self._camera     = CameraHandler()
        self._compositor = FrameCompositor()
        self._loader     = TemplateLoader(_IMAGES_DIR)

        self._templates:   dict               = {}
        self._active_name: str | None         = None
        self._captured:    list               = []
        self._current_slot: int               = 0
        self._countdown_left: int             = 0
        self._final_image                     = None
        self._cam_started: bool               = False

        self._frame_timer: QTimer | None      = None
        self._cd_timer:    QTimer | None      = None
        self._thumb_widgets: list[_FilterThumb] = []

        self._build_ui()
        self._wire()

    # ══════════════════════════════════════════════════════════════════════════
    # UI BUILD
    # ══════════════════════════════════════════════════════════════════════════

    def _build_ui(self):
        # Root: preview area left, filter rail right
        root = QHBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ── Left column: preview + status bar ─────────────────────────────────
        left = QVBoxLayout()
        left.setContentsMargins(0, 0, 0, 0)
        left.setSpacing(0)

        # Composite preview — fills all available space
        self._preview = QLabel()
        self._preview.setAlignment(Qt.AlignCenter)
        self._preview.setStyleSheet(f"background-color: {_C_BG};")
        self._preview.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        left.addWidget(self._preview, stretch=1)

        # Status bar at bottom of preview column
        status_bar = QWidget()
        status_bar.setFixedHeight(60)
        status_bar.setStyleSheet(f"background-color: #0A0A0A;")
        sb_lay = QHBoxLayout(status_bar)
        sb_lay.setContentsMargins(20, 0, 20, 0)

        self._status_lbl = QLabel("Select a filter →")
        self._status_lbl.setStyleSheet(
            f"color: {_C_ACCENT}; font-size: 16px; font-weight: bold; background: transparent;"
        )
        self._status_lbl.setAlignment(Qt.AlignVCenter | Qt.AlignLeft)

        self._hint_lbl = QLabel("Say  「 take photo 」")
        self._hint_lbl.setStyleSheet(
            f"color: {_C_HINT}; font-size: 13px; background: transparent;"
        )
        self._hint_lbl.setAlignment(Qt.AlignVCenter | Qt.AlignRight)

        sb_lay.addWidget(self._status_lbl, stretch=1)
        sb_lay.addWidget(self._hint_lbl)

        left.addWidget(status_bar)

        # ── Right column: filter rail ──────────────────────────────────────────
        rail_outer = QFrame()
        rail_outer.setFixedWidth(_RAIL_W)
        rail_outer.setStyleSheet(f"background-color: {_C_RAIL}; border-left: 1px solid #1A1A1A;")

        rail_lay = QVBoxLayout(rail_outer)
        rail_lay.setContentsMargins(0, 8, 0, 8)
        rail_lay.setSpacing(0)

        # Header
        hdr = QLabel("FILTERS")
        hdr.setFixedHeight(28)
        hdr.setAlignment(Qt.AlignCenter)
        hdr.setStyleSheet(
            f"color: {_C_DIM}; font-size: 9px; font-weight: bold; letter-spacing: 1px; background: transparent;"
        )
        rail_lay.addWidget(hdr)

        # Separator
        sep = QFrame()
        sep.setFrameShape(QFrame.HLine)
        sep.setFixedHeight(1)
        sep.setStyleSheet("background-color: #1A1A1A;")
        rail_lay.addWidget(sep)

        # Scroll area for thumbnails
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setStyleSheet(
            "QScrollArea { border: none; background: transparent; }"
            "QScrollBar:vertical { width: 0px; }"
        )

        self._rail_widget = QWidget()
        self._rail_widget.setStyleSheet(f"background: {_C_RAIL};")
        self._rail_layout = QVBoxLayout(self._rail_widget)
        self._rail_layout.setContentsMargins(0, 4, 0, 4)
        self._rail_layout.setSpacing(0)
        self._rail_layout.addStretch()

        scroll.setWidget(self._rail_widget)
        rail_lay.addWidget(scroll, stretch=1)

        # Assemble root
        root.addLayout(left, stretch=1)
        root.addWidget(rail_outer)
        self.setLayout(root)

        # Countdown overlay label (centred on preview)
        self._cd_lbl = QLabel("", self)
        self._cd_lbl.setAlignment(Qt.AlignCenter)
        self._cd_lbl.setStyleSheet(
            f"color: {_C_ACCENT}; font-size: 140px; font-weight: 900;"
            "background: rgba(0,0,0,160); border-radius: 16px;"
        )
        self._cd_lbl.setFixedSize(200, 200)
        self._cd_lbl.hide()

    # ══════════════════════════════════════════════════════════════════════════
    # SIGNAL WIRING
    # ══════════════════════════════════════════════════════════════════════════

    def _wire(self):
        bus.capture_photo.connect(self._on_capture_command)
        bus.filter_next.connect(self._on_filter_next)
        bus.filter_prev.connect(self._on_filter_prev)
        bus.filter_select.connect(self._on_filter_select)
        bus.switch_screen.connect(self._on_screen_switch)

    # ══════════════════════════════════════════════════════════════════════════
    # SHOW / HIDE — camera lifecycle
    # ══════════════════════════════════════════════════════════════════════════

    def showEvent(self, event):
        super().showEvent(event)
        self._start_camera()
        if not self._templates:
            self._load_templates()

    def hideEvent(self, event):
        super().hideEvent(event)
        self._stop_camera()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        # Keep countdown label centred over the preview
        self._recentre_countdown()

    def _recentre_countdown(self):
        px = self._preview.x() + (self._preview.width()  - self._cd_lbl.width())  // 2
        py = self._preview.y() + (self._preview.height() - self._cd_lbl.height()) // 2
        self._cd_lbl.move(px, py)

    # ══════════════════════════════════════════════════════════════════════════
    # CAMERA
    # ══════════════════════════════════════════════════════════════════════════

    def _start_camera(self):
        if self._cam_started:
            return
        try:
            self._camera.start()
            self._cam_started = True
        except RuntimeError as exc:
            logger.warning("Camera start failed: %s", exc)
            self._status_lbl.setText("No camera detected")
            return

        self._frame_timer = QTimer(self)
        self._frame_timer.timeout.connect(self._tick_frame)
        self._frame_timer.start(1000 // _FPS)

    def _stop_camera(self):
        if self._frame_timer:
            self._frame_timer.stop()
            self._frame_timer = None
        if self._cam_started:
            self._camera.stop()
            self._cam_started = False

    # ══════════════════════════════════════════════════════════════════════════
    # TEMPLATE LOADING + RAIL
    # ══════════════════════════════════════════════════════════════════════════

    def _load_templates(self):
        try:
            self._templates = self._loader.load()
        except FileNotFoundError as exc:
            logger.error("Template load error: %s", exc)
            self._status_lbl.setText("Template folder not found")
            return
        if not self._templates:
            self._status_lbl.setText("No templates found in assets/images")
            return
        self._populate_rail()
        # Auto-select first template
        first = list(self._templates.keys())[0]
        self._select_template(first)

    def _populate_rail(self):
        # Clear old thumbs
        for w in self._thumb_widgets:
            w.setParent(None)
        self._thumb_widgets.clear()

        # Remove stretch
        while self._rail_layout.count():
            item = self._rail_layout.takeAt(0)
            if item.widget():
                item.widget().setParent(None)

        for name, data in self._templates.items():
            pixmap = _make_thumb_pixmap(data["image"], _THUMB_SIZE)
            thumb  = _FilterThumb(name, pixmap, self._select_template)
            self._rail_layout.addWidget(thumb)
            self._thumb_widgets.append(thumb)

        self._rail_layout.addStretch()

    def _update_rail_highlight(self):
        for thumb in self._thumb_widgets:
            thumb.set_active(thumb._name == self._active_name)

    # ══════════════════════════════════════════════════════════════════════════
    # TEMPLATE SELECTION
    # ══════════════════════════════════════════════════════════════════════════

    def _select_template(self, name: str):
        if name == self._active_name:
            # Already active — still refresh visuals in case of re-click
            self._update_rail_highlight()
            self._update_status()
            return
        self._active_name   = name
        n                   = len(self._templates[name]["slots"])
        self._captured      = [None] * n
        self._current_slot  = 0
        self._final_image   = None
        self._update_rail_highlight()
        self._update_status()

    # ══════════════════════════════════════════════════════════════════════════
    # FRAME TICK — composite + display
    # ══════════════════════════════════════════════════════════════════════════

    def _tick_frame(self):
        if self._active_name is None:
            return

        live  = self._camera.get_frame()
        data  = self._templates[self._active_name]
        slots = data["slots"]
        n     = len(slots)

        frames = list(self._captured)
        if live is not None and self._current_slot < n:
            frames[self._current_slot] = live

        composed = self._compositor.compose(data["image"], slots, frames)
        self._display(composed)

    def _display(self, bgr: np.ndarray):
        """
        Letterbox/pillarbox the composed BGR image so it fills the preview
        QLabel without distortion — the same proportions as the template.
        """
        pw = self._preview.width()
        ph = self._preview.height()
        if pw <= 0 or ph <= 0:
            return

        h, w = bgr.shape[:2]
        scale = min(pw / w, ph / h)
        nw    = int(w * scale)
        nh    = int(h * scale)
        disp  = cv2.resize(bgr, (nw, nh), interpolation=cv2.INTER_AREA)

        # Centre on black canvas matching preview widget size
        canvas = np.zeros((ph, pw, 3), dtype=np.uint8)
        ox = (pw - nw) // 2
        oy = (ph - nh) // 2
        canvas[oy: oy + nh, ox: ox + nw] = disp

        rgb  = cv2.cvtColor(canvas, cv2.COLOR_BGR2RGB)
        qi   = QImage(rgb.data, pw, ph, 3 * pw, QImage.Format_RGB888).copy()
        self._preview.setPixmap(QPixmap.fromImage(qi))

    # ══════════════════════════════════════════════════════════════════════════
    # CAPTURE — countdown → snap → save
    # ══════════════════════════════════════════════════════════════════════════

    @pyqtSlot(int)
    def _on_filter_select(self, num: int):
        """Jump directly to filter number (1-based)."""
        if not self._templates:
            return
        names = list(self._templates.keys())
        idx = num - 1   # convert to 0-based
        if idx < 0 or idx >= len(names):
            logger.warning("filter_select: number %d out of range (have %d filters)", num, len(names))
            return
        target = names[idx]
        logger.info("filter_select: jumping to %s (index %d)", target, idx)
        self._active_name = None   # force select
        self._select_template(target)

    @pyqtSlot()
    def _on_filter_next(self):
        if not self._templates:
            logger.warning("filter_next: no templates loaded")
            return
        names = list(self._templates.keys())
        if self._active_name is None:
            self._select_template(names[0])
            return
        idx = names.index(self._active_name)
        next_name = names[(idx + 1) % len(names)]
        logger.info("filter_next: %s -> %s", self._active_name, next_name)
        self._active_name = None   # force _select_template to not skip
        self._select_template(next_name)

    @pyqtSlot()
    def _on_filter_prev(self):
        if not self._templates:
            logger.warning("filter_prev: no templates loaded")
            return
        names = list(self._templates.keys())
        if self._active_name is None:
            self._select_template(names[-1])
            return
        idx = names.index(self._active_name)
        prev_name = names[(idx - 1) % len(names)]
        logger.info("filter_prev: %s -> %s", self._active_name, prev_name)
        self._active_name = None   # force _select_template to not skip
        self._select_template(prev_name)

    @pyqtSlot()
    def _on_capture_command(self):
        """Called by voice command 'take photo'."""
        if self._active_name is None:
            self._status_lbl.setText("Pick a filter first!")
            return
        n = len(self._templates[self._active_name]["slots"])
        if self._current_slot >= n:
            return
        if self._countdown_left > 0:
            return   # already counting down
        self._start_countdown()

    def _start_countdown(self):
        self._countdown_left = _COUNTDOWN
        self._cd_lbl.setText(str(self._countdown_left))
        self._cd_lbl.show()
        self._recentre_countdown()

        self._cd_timer = QTimer(self)
        self._cd_timer.timeout.connect(self._tick_countdown)
        self._cd_timer.start(1000)

    def _tick_countdown(self):
        self._countdown_left -= 1
        if self._countdown_left > 0:
            self._cd_lbl.setText(str(self._countdown_left))
        else:
            self._cd_timer.stop()
            self._cd_lbl.hide()
            self._countdown_left = 0
            self._do_capture()

    def _do_capture(self):
        frame = self._camera.get_frame()
        if frame is None:
            self._status_lbl.setText("No camera frame — try again")
            return

        self._captured[self._current_slot] = frame.copy()
        self._current_slot += 1

        n = len(self._templates[self._active_name]["slots"])
        if self._current_slot < n:
            # More slots to fill
            self._update_status()
        else:
            # All slots filled → build final composite + auto-save
            data = self._templates[self._active_name]
            self._final_image = self._compositor.compose(
                data["image"], data["slots"], self._captured
            )
            self._auto_save()

    def _auto_save(self):
        if self._final_image is None:
            return
        ts   = datetime.now().strftime("%Y%m%d_%H%M%S")
        name = self._active_name or "photo"
        path = str(_CAPTURES / f"photobooth_{name}_{ts}.png")
        cv2.imwrite(path, self._final_image, [cv2.IMWRITE_PNG_COMPRESSION, 2])
        logger.info("Photobooth saved: %s", path)
        bus.photo_captured.emit(path)

        self._status_lbl.setText("📸  Saved!")
        self._hint_lbl.setText(f"{os.path.basename(path)}")
        self._status_lbl.setStyleSheet(
            f"color: {_C_ACCENT}; font-size: 16px; font-weight: bold; background: transparent;"
        )
        # Reset after 3 s
        QTimer.singleShot(3000, self._reset_after_save)

    def _reset_after_save(self):
        if self._active_name:
            n = len(self._templates[self._active_name]["slots"])
            self._captured     = [None] * n
            self._current_slot = 0
            self._final_image  = None
        self._update_status()
        self._hint_lbl.setText("Say  「 take photo 」")

    # ══════════════════════════════════════════════════════════════════════════
    # STATUS BAR
    # ══════════════════════════════════════════════════════════════════════════

    def _update_status(self):
        if self._active_name is None:
            self._status_lbl.setText("Select a filter →")
            return
        n     = len(self._templates[self._active_name]["slots"])
        slot  = self._current_slot + 1
        label = self._active_name.replace("temp_", "Filter #")
        if n == 1:
            self._status_lbl.setText(f"{label}  •  Tap to snap")
        else:
            self._status_lbl.setText(f"{label}  •  Photo {slot} of {n}")

    # ══════════════════════════════════════════════════════════════════════════
    # SCREEN SWITCH
    # ══════════════════════════════════════════════════════════════════════════

    @pyqtSlot(str)
    def _on_screen_switch(self, key: str):
        if key == "photo":
            # Reconnect capture signal (safety in case it was disconnected)
            try:
                bus.capture_photo.connect(self._on_capture_command)
            except Exception:
                pass
        else:
            try:
                bus.capture_photo.disconnect(self._on_capture_command)
            except Exception:
                pass